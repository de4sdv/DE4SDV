/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * The function owners and exchanges are unchanged. No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring logical architecture.
 *
 * INC-ODD-001, phase 7: the logical architecture of the runtime ODD monitor.
 * Which technology-independent logical elements realize the seven functions of
 * phase 6?
 *
 * The decomposition subject is the system of interest one level inside its
 * phase 6 functional boundary. ODDComplianceMonitorLogicalSystem specializes
 * ODDComplianceMonitorFunctionalBoundary under the LogicalArchitecture anchor,
 * keeps its five boundary ports, and owns five logical elements. All phase 2
 * context elements stay outside and undivided. Functions stay in phase 6.
 * ODDMonitoringResponsibility assigns each function to its logical element.
 * The standalone monitor and the vehicle use these assignments.
 * An allocation assigns responsibility only; it
 * makes no realization, deployment, safety, or runtime claim.
 *
 * Five logical elements carry seven functions (owner decision of 2026-12-05).
 * Functions share a logical element when nothing asks for separate placement.
 * They split where a requirement constrains an exchange, an observability
 * boundary isolates observation sources, or publication stays one-way. The
 * ruleset authority loads the projected ODD ruleset and records monitor run
 * identity before the first Current Operational Domain (COD) sample. Both
 * functions share startup custody with zero downstream runtime input, so they
 * share one logical element. The observation supervisor takes onboard vehicle
 * observations and external world observations on separate inputs, assembles
 * the COD sample, and enforces 200 ms freshness. It stands alone so onboard
 * sensing stays separate from external world feeds
 * (gapODDObservabilityOracleVsOnboard) and from compliance logic. The
 * compliance evaluator classifies each supervised sample within 100 ms into
 * four fail-closed states and enforces 3.0 s to 3.5 s continuous recovery
 * hysteresis. It stands alone as the single authority for monitor compliance
 * state transitions. The engagement gate computes exit-condition triggers,
 * tracks active highway assistance, gates engagement requests, and holds the
 * post-disengagement manual re-engagement latch. Exit triggering and
 * engagement gating share the single gate output and active-assistance state,
 * so both share one logical element. The status publisher emits monitor state
 * and active cause within 200 ms on a separate channel and feeds zero upstream
 * element. It stands alone to keep status publication strictly one-way
 * (gapODDHmiPresentationBoundaryOpen).
 *
 * Five boundary delegations link the inherited ports to the elements that take
 * or provide their items. Onboard and external observations delegate
 * separately to the observation supervisor, while driver activation requests
 * delegate to the engagement gate alone. Engagement gate commands leave from
 * the engagement gate, and status publications leave from the status
 * publisher. Inside, projected ruleset bounds run from the ruleset authority
 * to the observation supervisor and the compliance evaluator. Supervised COD
 * samples run from the observation supervisor to the compliance evaluator.
 * Compliance assessments run from the compliance evaluator to the engagement
 * gate and the status publisher. Gate decision events run from the engagement
 * gate to the status publisher. Zero connections run back from the status
 * publisher or engagement gate into upstream elements, and zero ports touch
 * the independent emergency braking path. REQ-ODD-009 constrains the platform
 * path carrying monitor outputs, and REQ-ODD-012 forbids commands, gates, or
 * overrides to the independent emergency braking path. Phase 8 carries both
 * design constraints by the elements that it places on those paths. Nothing
 * here names a platform, process, transport, serialization format, or signal
 * catalogue.
 */

package DE4SDV_ODDMonitoringLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDComplianceMonitorFunctionalBoundary;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDMonitoringFunctionalFlow;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::oddMonitoringFunctionalFlow;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDOnboardObservationInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDExternalWorldObservationInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDAssistanceActivationRequestInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDEngagementGateOutbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDStatusPublicationOutbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDProjectedRulesetBounds;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDSupervisedCODSample;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDComplianceAssessment;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDGateDecisionEvent;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* The ports of the exchanges inside the runtime ODD monitor */

  port def ODDRulesetBoundsOutbound {
    doc /*
     * Output port for projected ODD ruleset bounds. The ruleset authority
     * supplies loaded highway bounds after startup ruleset load and
     * run-identity recording.
     */
    out item oddRulesetBounds : ODDProjectedRulesetBounds;
  }

  port def ODDRulesetBoundsInbound {
    doc /*
     * Input port for projected ODD ruleset bounds. Observation supervision and
     * compliance evaluation consume the active bounds with zero hard-coded
     * overrides.
     */
    in item oddRulesetBounds : ODDProjectedRulesetBounds;
  }

  port def ODDSupervisedCODSampleOutbound {
    doc /*
     * Output port for supervised COD samples. The observation supervisor gives
     * the compliance evaluator each assembled COD sample with validity,
     * freshness age, and stream-silence flags.
     */
    out item oddSupervisedSample : ODDSupervisedCODSample;
  }

  port def ODDSupervisedCODSampleInbound {
    doc /*
     * Input port for supervised COD samples. The compliance evaluator takes
     * each supervised COD sample for 100 ms simulation-time fail-closed
     * classification.
     */
    in item oddSupervisedSample : ODDSupervisedCODSample;
  }

  port def ODDComplianceAssessmentOutbound {
    doc /*
     * Output port for compliance assessments. The compliance evaluator gives
     * the engagement gate and status publisher each monitor state, active
     * cause, evaluation time, and startup recovery flag.
     */
    out item oddComplianceAssessment : ODDComplianceAssessment;
  }

  port def ODDComplianceAssessmentInbound {
    doc /*
     * Input port for compliance assessments. The engagement gate and status
     * publisher take each fail-closed compliance assessment without feeding
     * anything back.
     */
    in item oddComplianceAssessment : ODDComplianceAssessment;
  }

  port def ODDGateDecisionEventOutbound {
    doc /*
     * Output port for engagement gate decision events. The engagement gate
     * gives the status publisher each permit, inhibition, or controlled
     * disengagement event.
     */
    out item oddGateEvent : ODDGateDecisionEvent;
  }

  port def ODDGateDecisionEventInbound {
    doc /*
     * Input port for engagement gate decision events. The status publisher
     * takes each gate decision event so every inhibition or exit triggers a
     * status publication within 200 ms of simulation time.
     */
    in item oddGateEvent : ODDGateDecisionEvent;
  }

  /* The five logical elements of the runtime ODD monitor */

  part def ODDRulesetAuthority {
    doc /*
     * Carries startup loading of the projected ODD ruleset and recording of
     * monitor run identity (REQ-ODD-001 and REQ-ODD-013). At startup, this
     * element loads all highway operational bounds exclusively from the
     * deterministic SysML-projected ODD ruleset with zero hard-coded
     * overrides. Before the first COD sample, it records the monitor run
     * identity binding projected artifact digests, build commit, source diff,
     * and verbatim runtime settings. Both functions share startup custody with
     * zero downstream runtime input, so both share one logical element. It
     * gives active ruleset bounds to the observation supervisor and compliance
     * evaluator and takes nothing from another logical element. Phase 8
     * selects the concrete ruleset loader, file layout, and startup identity
     * recorder.
     */
    port oddRulesetBoundsOut : ODDRulesetBoundsOutbound;
  }

  part def ODDObservationSupervisor {
    doc /*
     * Carries COD sample assembly and freshness supervision across separate
     * observation inputs (REQ-ODD-002, REQ-ODD-005, and REQ-ODD-007). It takes
     * onboard vehicle observations and external world observations on two
     * distinct ports so onboard sensing stays separate from external world
     * feeds (gapODDObservabilityOracleVsOnboard). Using loaded ruleset bounds,
     * it checks sample validity, perception health, known attribute values,
     * and 0 ms to 200 ms simulation-time freshness. It flags every explicit
     * invalid sample and every stream silence past 200 ms of simulation time,
     * and passes supervised samples only to the compliance evaluator. It
     * stands alone to isolate observation-source separation and freshness
     * supervision from compliance state logic. Phase 8 maps its onboard and
     * external inputs to concrete software interfaces and signal types.
     */
    port oddOnboardInputIn : ODDOnboardObservationInbound;
    port oddWorldInputIn : ODDExternalWorldObservationInbound;
    port oddSupervisorRulesetIn : ODDRulesetBoundsInbound;
    port oddSupervisedSampleOut : ODDSupervisedCODSampleOutbound;
  }

  part def ODDComplianceEvaluator {
    doc /*
     * Carries fail-closed COD compliance evaluation and continuous recovery
     * hysteresis (REQ-ODD-002, REQ-ODD-005, REQ-ODD-007, and REQ-ODD-010). It
     * starts each run in unknownFailClosed through startup warm-up. It
     * evaluates each supervised sample against all loaded restrictive bounds
     * within 100 ms of simulation time. It enters outOfODD when a fresh valid
     * sample violates any bound. It enters unknownFailClosed on any invalid
     * sample or stream silence past 200 ms of simulation time. It restores
     * inODD or boundaryWarning only after continuous fresh valid in-ODD
     * observations hold for 3.0 s to 3.5 s of simulation time. Any
     * interruption resets that recovery timer. It stands alone as the single
     * authority for monitor compliance state transitions and supplies
     * assessments to the engagement gate and status publisher. Phase 8
     * realizes this element in monitor software.
     */
    port oddEvaluatorRulesetIn : ODDRulesetBoundsInbound;
    port oddSupervisedSampleIn : ODDSupervisedCODSampleInbound;
    port oddComplianceAssessmentOut : ODDComplianceAssessmentOutbound;
  }

  part def ODDEngagementGate {
    doc /*
     * Carries exit-condition trigger computation and highway engagement gating
     * (REQ-ODD-003, REQ-ODD-004, REQ-ODD-005, REQ-ODD-006, REQ-ODD-007, and
     * REQ-ODD-011). During pre-activation, it outputs a permit gate within 200
     * ms of simulation time upon request when inODD or boundaryWarning after
     * startup recovery. During pre-activation, it outputs an inhibition gate
     * within 200 ms of simulation time upon request when outOfODD,
     * unknownFailClosed, or latched. It tracks active highway assistance from
     * its issued gate history and driver requests, driving the single gate
     * output toward the driver-assistance candidate. While assistance is
     * active, it issues controlled disengagement within 300 ms of simulation
     * time on ODD departure. While assistance is active, it triggers within
     * 200 ms of simulation time after an invalid sample. During active stream
     * silence, it triggers in (200 ms, 400 ms] of simulation time after the
     * last fresh valid sample. It asserts zero disengagement triggers while
     * the monitor state stays inODD or boundaryWarning. After controlled
     * disengagement, it latches inhibition until a new driver request arrives
     * strictly after inODD or boundaryWarning eligibility returns. Exit
     * triggering and engagement gating share active-assistance state and the
     * single gate output, so both share one logical element. It sends gate
     * decision events only to the status publisher and touches no independent
     * emergency braking path. Phase 8 realizes its output over the platform
     * path constrained by REQ-ODD-009 and REQ-ODD-012.
     */
    port oddDriverRequestIn : ODDAssistanceActivationRequestInbound;
    port oddGateAssessmentIn : ODDComplianceAssessmentInbound;
    port oddGateCommandOut : ODDEngagementGateOutbound;
    port oddGateDecisionEventOut : ODDGateDecisionEventOutbound;
  }

  part def ODDStatusPublisher {
    doc /*
     * Carries separate publication of monitor compliance state and active
     * cause (REQ-ODD-008). Upon every compliance state transition or
     * engagement inhibition event, it emits a status publication within 200 ms
     * of simulation time. Each publication identifies current compliance
     * state, simulation timestamp, and active inhibition or exit cause on a
     * channel distinct from collision warnings. It takes compliance
     * assessments from the compliance evaluator and gate decision events from
     * the engagement gate, and feeds zero upstream element. It stands alone so
     * status publication stays strictly one-way
     * (gapODDHmiPresentationBoundaryOpen). Phase 8 realizes its output over
     * the platform path constrained by REQ-ODD-009.
     */
    port oddStatusAssessmentIn : ODDComplianceAssessmentInbound;
    port oddStatusGateEventIn : ODDGateDecisionEventInbound;
    port oddStatusOutputOut : ODDStatusPublicationOutbound;
  }

  /* The runtime ODD monitor one level inside its boundary */

  #LogicalArchitecture part def ODDComplianceMonitorLogicalSystem :> ODDComplianceMonitorFunctionalBoundary {
    doc /*
     * The runtime ODD monitor of phase 2, one level inside the phase 6
     * functional boundary, with five logical elements and eleven connections.
     * The five inherited boundary ports delegate to the elements that take or
     * provide their items. Onboard vehicle observations and external world
     * observations delegate separately to the observation supervisor, and
     * driver activation requests delegate to the engagement gate alone.
     * Engagement gate commands leave from the engagement gate, and status
     * publications leave from the status publisher. Inside, projected ruleset
     * bounds run from the ruleset authority to the observation supervisor and
     * the compliance evaluator. Supervised COD samples run from the
     * observation supervisor to the compliance evaluator. Compliance
     * assessments run from the compliance evaluator to the engagement gate and
     * the status publisher. Gate decision events run from the engagement gate
     * to the status publisher. The ruleset authority takes zero runtime
     * inputs, and neither the engagement gate nor the status publisher feeds
     * back to any upstream element. Zero ports or connections touch the
     * independent emergency braking path. This definition names no platform,
     * process, transport, serialization format, or signal catalogue.
     * The local views show oddComplianceMonitorLogicalSystem.
     * It depicts the context's oddComplianceMonitor, whose definition
     * ODDComplianceMonitorLogicalSystem specializes, and is bound to nothing.
     */
    part oddRulesetAuthority : ODDRulesetAuthority;
    part oddObservationSupervisor : ODDObservationSupervisor;
    part oddComplianceEvaluator : ODDComplianceEvaluator;
    part oddEngagementGate : ODDEngagementGate;
    part oddStatusPublisher : ODDStatusPublisher;

    // The boundary items, delegated from the inherited ports of phase 6.
    connection oddOnboardObservationDelegation
      connect onboardObservationIn to oddObservationSupervisor.oddOnboardInputIn;
    connection oddExternalWorldObservationDelegation
      connect externalWorldObservationIn to oddObservationSupervisor.oddWorldInputIn;
    connection oddActivationRequestDelegation
      connect activationRequestIn to oddEngagementGate.oddDriverRequestIn;
    connection oddEngagementGateDelegation
      connect oddEngagementGate.oddGateCommandOut to engagementGateOut;
    connection oddStatusPublicationDelegation
      connect oddStatusPublisher.oddStatusOutputOut to statusPublicationOut;

    // The exchanges between the logical elements.
    connection oddRulesetToSupervisorExchange
      connect oddRulesetAuthority.oddRulesetBoundsOut to oddObservationSupervisor.oddSupervisorRulesetIn;
    connection oddRulesetToEvaluatorExchange
      connect oddRulesetAuthority.oddRulesetBoundsOut to oddComplianceEvaluator.oddEvaluatorRulesetIn;
    connection oddSupervisedSampleExchange
      connect oddObservationSupervisor.oddSupervisedSampleOut to oddComplianceEvaluator.oddSupervisedSampleIn;
    connection oddAssessmentToGateExchange
      connect oddComplianceEvaluator.oddComplianceAssessmentOut to oddEngagementGate.oddGateAssessmentIn;
    connection oddAssessmentToPublisherExchange
      connect oddComplianceEvaluator.oddComplianceAssessmentOut to oddStatusPublisher.oddStatusAssessmentIn;
    connection oddGateEventToPublisherExchange
      connect oddEngagementGate.oddGateDecisionEventOut to oddStatusPublisher.oddStatusGateEventIn;
  }

  part oddComplianceMonitorLogicalSystem : ODDComplianceMonitorLogicalSystem {
    doc /*
     * The local views use this part to show the runtime ODD monitor.
     * It depicts the context's oddComplianceMonitor and is bound to nothing.
     */
  }

  /* Function-to-logical-element allocations (allocatedTo) */

  allocation def ODDMonitoringResponsibility {
    end oddBehavior : ODDMonitoringFunctionalFlow;
    end oddOwner : ODDComplianceMonitorLogicalSystem;

    allocation oddLoadRulesetAllocation
      allocate oddBehavior.oddLoadProjectedODDRuleset to oddOwner.oddRulesetAuthority;
    allocation oddRecordRunIdentityAllocation
      allocate oddBehavior.oddRecordMonitorRunIdentity to oddOwner.oddRulesetAuthority;
    allocation oddSuperviseCODAllocation
      allocate oddBehavior.oddSuperviseCODObservations to oddOwner.oddObservationSupervisor;
    allocation oddEvaluateComplianceAllocation
      allocate oddBehavior.oddEvaluateCODCompliance to oddOwner.oddComplianceEvaluator;
    allocation oddTriggerDisengagementAllocation
      allocate oddBehavior.oddTriggerControlledDisengagement to oddOwner.oddEngagementGate;
    allocation oddGateEngagementAllocation
      allocate oddBehavior.oddGateHighwayEngagement to oddOwner.oddEngagementGate;
    allocation oddPublishStatusAllocation
      allocate oddBehavior.oddPublishMonitorStatus to oddOwner.oddStatusPublisher;
  }

  allocation oddMonitoringAssignment : ODDMonitoringResponsibility
    allocate oddMonitoringFunctionalFlow to oddComplianceMonitorLogicalSystem;

  /* Views */

  concern oddMonitoringLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * System architects and software developers need the logical elements of
     * the runtime ODD monitor one level inside its functional boundary. Before
     * phase 8 allocates each logical element to physical and software
     * elements, they need to see which logical elements exist. They also need
     * each element's responsibility, its ports, and why each stands alone.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view oddMonitoringLogicalStructureView {
    viewpoint oddLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame oddMonitoringLogicalStructureConcern;
    }
    expose oddComplianceMonitorLogicalSystem;
    expose oddComplianceMonitorLogicalSystem::oddRulesetAuthority;
    expose oddComplianceMonitorLogicalSystem::oddObservationSupervisor;
    expose oddComplianceMonitorLogicalSystem::oddComplianceEvaluator;
    expose oddComplianceMonitorLogicalSystem::oddEngagementGate;
    expose oddComplianceMonitorLogicalSystem::oddStatusPublisher;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern oddMonitoringFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*
     * System architects and verification engineers need each function of phase
     * 6 allocated to the logical element that carries it. They also need each
     * logical element to carry a function before phase 8 allocates logical
     * elements and phase 10 verifies their requirements.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view oddMonitoringFunctionMappingView : MVD::MatrixView {
    viewpoint oddFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame oddMonitoringFunctionMappingConcern;
    }
    view :>> rowView {
      expose oddMonitoringFunctionalFlow::oddLoadProjectedODDRuleset;
      expose oddMonitoringFunctionalFlow::oddRecordMonitorRunIdentity;
      expose oddMonitoringFunctionalFlow::oddSuperviseCODObservations;
      expose oddMonitoringFunctionalFlow::oddEvaluateCODCompliance;
      expose oddMonitoringFunctionalFlow::oddTriggerControlledDisengagement;
      expose oddMonitoringFunctionalFlow::oddGateHighwayEngagement;
      expose oddMonitoringFunctionalFlow::oddPublishMonitorStatus;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose oddComplianceMonitorLogicalSystem::oddRulesetAuthority;
      expose oddComplianceMonitorLogicalSystem::oddObservationSupervisor;
      expose oddComplianceMonitorLogicalSystem::oddComplianceEvaluator;
      expose oddComplianceMonitorLogicalSystem::oddEngagementGate;
      expose oddComplianceMonitorLogicalSystem::oddStatusPublisher;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_ODDMonitoringLogicalArchitecture::ODDMonitoringResponsibility::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern oddMonitoringInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*
     * Systems engineers and software developers need the exchanges of the
     * runtime ODD monitor between its logical elements, each carried item, and
     * its direction. Five boundary delegations connect the inherited ports,
     * keeping onboard and external observations separate and leaving zero path
     * to independent emergency braking. Projected ruleset bounds run from the
     * ruleset authority to the observation supervisor and compliance evaluator
     * before the first COD sample. Supervised COD samples run to the
     * compliance evaluator, and compliance assessments run to the engagement
     * gate and status publisher. Gate decision events run to the status
     * publisher. Zero feedback runs from the engagement gate or status
     * publisher into upstream elements. Phase 8 maps these exchanges onto
     * concrete software interfaces and platform paths.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view oddMonitoringInternalExchangeView {
    viewpoint oddInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame oddMonitoringInternalExchangeConcern;
    }
    expose oddComplianceMonitorLogicalSystem;
    expose oddComplianceMonitorLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}

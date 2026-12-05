/*
 * DE4SDV middleware integration framing model slice for the Eclipse S-CORE
 * realization.
 *
 * INC-MW-011 frames the realization of the DE4SDV middleware integration
 * layer on Eclipse S-CORE: the EclipseSCORE variant of the SDV platform
 * stack, in a member product with two execution domains under a hypervisor.
 * The Linux host runs Autoware, Eclipse S-CORE and the Autoware-to-S-CORE
 * adapter; an AAOS SDV guest runs the HMI. The reference vehicle speed
 * travels over S-CORE communication into Autoware. The AEBS signals of the
 * Autoware-based AEBS stack on the Linux host travel over S-CORE
 * communication inside the host, and the S-CORE SOME/IP gateway carries them
 * across the domain boundary to the HMI in the guest. One increment identity
 * spans phases 0 to 11: this framing slice, the needs, requirements,
 * physical/software realization, variability and configuration, and
 * verification-evidence slices that follow, and the baseline decision with
 * its published views all belong to it.
 *
 * Predecessor relationship: the increment builds on the closed INC-MW-010
 * baseline and on the INC-MW-002 to INC-MW-007 baseline (ASM-MW-023). It
 * does not reopen, extend, or retroactively satisfy the closed baseline,
 * copies no S-CORE code into DE4SDV, and makes no safety, cybersecurity or
 * compliance claim.
 */

package DE4SDV_MiddlewareSCOREFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  occurrence def SCOREMiddlewareIntegrationIncrement :> EngineeringIncrement;

  occurrence <'INC-MW-011'> scoreMiddlewareIntegrationIncrement : SCOREMiddlewareIntegrationIncrement {
    doc /*
     * INC-MW-011: middleware integration on Eclipse S-CORE in a member product
     * with two execution domains under a hypervisor. A Linux host runs
     * Autoware, S-CORE, and the adapter. An AAOS SDV guest runs the HMI. One
     * increment identity spans phases 0 to 11, from framing through
     * verification evidence to the baseline decision and its views. This
     * framing slice and the needs, requirements, physical/software
     * realization, configuration, and verification-evidence slices all belong
     * to this increment.
     */
  }

  requirement scoreMiddlewareProblemStatement : ProblemStatement {
    doc /*
     * DE4SDV's middleware integration layer is realized only on AAOS SDV
     * (INC-MW-008). The product line names Eclipse S-CORE as a middleware
     * alternative. However, no evidence shows that S-CORE can realize the
     * layer, and no planned member product uses it. Also, the product model
     * cannot describe the needed product: Autoware and S-CORE on a Linux host
     * with an AAOS SDV guest for the HMI.
     * Until that changes, S-CORE stays a reference-only alternative of the
     * governed product-line scope (ADR 0014). Until then, product-line
     * engineers, architects and reviewers cannot judge it as an open-source
     * automotive middleware option.
     */
    subject increment : SCOREMiddlewareIntegrationIncrement;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder maintainer : Maintainer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  item scoreMiddlewareEngineeringQuestion : IncrementEngineeringQuestion {
    doc /*
     * Can Eclipse S-CORE, pinned at v0.9.0, realize DE4SDV's middleware
     * integration layer on the Linux host of a two-domain member product? That
     * layer covers the six logical components of MiddlewareSystem, with the
     * application decoupled through the adapter. Specifically, can S-CORE
     * communication carry two flows?
     * - The reference vehicle speed reaches Autoware.
     * - The AEBS signals of the Autoware-based AEBS stack on the Linux host
     *   reach the HMI in the AAOS SDV guest.
     * Which middleware capabilities and cross-domain paths stay open?
     */
  }

  item scoreMiddlewareLifecycleDecision : IncrementLifecycleDecision {
    doc /*
     * Base this decision on the realization coverage and the runnable proof.
     * First, decide whether Eclipse S-CORE is a viable realization of the
     * middleware feature for the two-domain member product. That product runs
     * Autoware on S-CORE on a Linux host, with an AAOS SDV HMI guest under a
     * hypervisor. Second, decide whether that product can become a declared
     * member product. Eclipse S-CORE is a reference-only alternative in the
     * governed product-line scope (ADR 0014). Therefore, declaring the member
     * needs a scope revision that the owner accepts in an architecture
     * decision record.
     */
  }

  item scoreMiddlewareScope : IncrementScope {
    doc /* The engineering question and the charter set the realization, member-product, and platform scope of INC-MW-011. The nested parts are the two signal paths later slices trace to. The OutOfScopeItem parts of this package bound this scope. */
    item referenceVehicleSpeedPathInScope : InScopeItem {
      doc /* This item covers the reference vehicle-speed path (VSS Vehicle.Speed) over S-CORE communication into the same Autoware consumer. It compares like for like with the AAOS SDV realization of INC-MW-008 over the same reference signal. Its evidence is comparable with the retained evidence of INC-MW-010. */
    }
    item hmiPathInScope : InScopeItem {
      doc /*
       * The one-way cross-domain HMI path from S-CORE on the Linux host into
       * the AAOS SDV guest, as a product interface of the member product. It
       * carries the AEBS signals of the Autoware-based AEBS stack with the
       * per-field provenance that INC-AEBS-010 assigns:
       * - the native Autoware AEB outputs (RSS, the filtered obstacle cloud
       *   and the intervention diagnostic);
       * - the DE4SDV coordinator's warning request, braking request and
       *   intervention lifecycle state (MONITORING, WARNING, INTERVENTION,
       *   RELEASED).
       * Coordinator output is never relabeled as native Autoware output.
       */
    }
  }

  part def SCOREMiddlewareIntegrationLayer {
    doc /*
     * This definition is the INC-MW-011 system of interest: the middleware
     * integration layer of the two-domain member product. On the Linux host,
     * it combines the Autoware-to-S-CORE adapter with the S-CORE services that
     * realize the six logical components of MiddlewareSystem. Those components
     * are signal translation, diagnostic proxy, lifecycle bridge, health
     * proxy, update coordination, and service binding. The layer also includes
     * the one-way cross-domain HMI path into the AAOS SDV guest up to the HMI
     * application. It is part of the member product, not an engineering
     * instrument. The HMI application in the guest is part of the member
     * product but outside the system of interest. The needs and requirements
     * of this increment take the layer as their subject, and its
     * physical/software realization specializes it.
     */
  }

  part scoreMiddlewareIntegrationLayer : SCOREMiddlewareIntegrationLayer {
    doc /*
     * This part is the middleware integration layer realized on Eclipse S-CORE
     * on the Linux host of the two-domain member product. It extends up to the
     * HMI application in the AAOS SDV guest. The charter references it as the
     * system of interest.
     */
  }

  item scoreMiddlewareCharter : IncrementCharter {
    doc /*
     * Charter declaration of the increment; traces are the native
     * relationships of this package. The applicable phases cover framing,
     * concern framing, operational context, capability classification, needs,
     * requirements, and functional and logical architecture. They also cover
     * physical/software realization, variability and configuration,
     * verification evidence, and the baseline decision with its published
     * views. Phases 1 to 3 and 6 to 7 are declared because this increment
     * revalidates the INC-MW-002 to INC-MW-007 middleware baseline for the
     * S-CORE variant. It also extends that baseline where the two-domain
     * member needs it: the cross-domain HMI path and the per-execution-domain
     * platform. Phase 11 is declared
     * because the lifecycle decision and the scope-revision decision record
     * that admits the member are baseline work.
     * Each later slice belongs to this increment and is not a second
     * increment identity. Owner, expected artifacts and expected review
     * evidence are declarations, not completion or review evidence. The
     * expected artifacts name the packages of phases 0 to 9 and the
     * verification-evidence package of phase 10. Each later slice adds its
     * own package when it is authored. The system of interest is
     * the middleware integration layer: the needs and requirements take it
     * as their subject, the problem statement keeps the increment.
     */
    attribute :>> applicablePhases = (MethodPhase::phase0_incrementFraming, MethodPhase::phase1_concernFraming, MethodPhase::phase2_operationalContext, MethodPhase::phase3_capabilityClassification, MethodPhase::phase4_needs, MethodPhase::phase5_requirements, MethodPhase::phase6_functionalArchitecture, MethodPhase::phase7_logicalArchitecture, MethodPhase::phase8_physicalRealization, MethodPhase::phase9_variabilityConfiguration, MethodPhase::phase10_vvEvidence, MethodPhase::phase11_baseline);
    ref occurrence :>> increment = DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationIncrement;
    ref part :>> systemOfInterest = DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    attribute :>> owner = "DE4SDV maintainers";
    attribute :>> expectedArtifacts = ("DE4SDV_MiddlewareSCOREFraming", "DE4SDV_MiddlewareSCOREOperationalContext", "DE4SDV_MiddlewareSCOREFeatureClassification", "DE4SDV_MiddlewareSCORENeedsRequirements", "DE4SDV_MiddlewareSCOREFunctionalArchitecture", "DE4SDV_MiddlewareSCORELogicalArchitecture", "DE4SDV_MiddlewareSCOREPhysicalSoftwareRealization", "DE4SDV_MiddlewareSCOREVariabilityConfiguration", "DE4SDV_MiddlewareSCOREVerificationEvidence");
    attribute :>> expectedReviewEvidence = ("exact-head licensed SysML validation of the increment model slices", "repository gates and the Method Check at the reviewed head", "retained evidence of the runnable proof: the reference vehicle speed over S-CORE into Autoware and the AEBS signals over S-CORE inside the Linux host and over the S-CORE SOME/IP gateway to the HMI in the AAOS SDV guest");
  }

  /* Qualified references to the accepted baseline and to the platform-stack
   * variants the increment realizes (no restatement of their content). */
  dependency scoreIncrementToClosedMiddlewareBaseline
    from scoreMiddlewareIntegrationIncrement to DE4SDV_MiddlewareVerificationEvidence::boundedBaselineDecision010;
  dependency scoreLayerRealizesLogicalMiddlewareSystem
    from scoreMiddlewareIntegrationLayer to DE4SDV_MiddlewareLogicalArchitecture::system;
  dependency scoreLayerOnEclipseSCOREVariant
    from scoreMiddlewareIntegrationLayer to DE4SDV_SDVPlatformStack::EclipseSCORE;
  dependency scoreLayerOnAutowareToSCOREAdapter
    from scoreMiddlewareIntegrationLayer to DE4SDV_SDVPlatformStack::AutowareToSCOREAdapter;

  item complianceClaimOutOfScope : OutOfScopeItem {
    doc /*
     * ISO 26262, ISO 21434, UN R152, UN R155 and UN R156 conformance or
     * compliance claims. The safety and security process of the S-CORE
     * project is not a DE4SDV safety or security claim. Also, the HMI in the
     * AAOS SDV guest is not claimed as the AEBS driver warning.
     */
  }
  item qnxAndHardwareTargetsOutOfScope : OutOfScopeItem {
    doc /* QNX and hardware targets; the proof runs on Linux x86_64. */
  }
  item scoreSourceVendoringOutOfScope : OutOfScopeItem {
    doc /* Copying (vendoring) S-CORE code into DE4SDV. */
  }
  item otherStackVariantsOutOfScope : OutOfScopeItem {
    doc /* The Apollo, Openpilot and AUTOSAR Adaptive variants of the platform stack. */
  }
  item closedMiddlewareBaselineOutOfScope : OutOfScopeItem {
    doc /* Reopening the closed INC-MW-010 baseline or extending its retained evidence. */
  }
  item scoreUpstreamEngagementOutOfScope : OutOfScopeItem {
    doc /*
     * Engagement with the Eclipse S-CORE project beyond defect reports, and
     * endorsement by it; the increment claims neither. With the owner's
     * approval, DE4SDV reported the gateway integration defects upstream on
     * 2026-10-22 (GAP-MW-036). Code contributions, and a cross-domain
     * integration test for the gateway, stay a later decision of the owner.
     */
  }

  item asmSCOREBaselinePinned : IncrementAssumption {
    doc /*
     * ASM-MW-021: Eclipse S-CORE v0.9.0 is the pinned baseline:
     * eclipse-score/reference_integration tag v0.9.0, commit
     * 71b00dda29e73433064f0b2536e916099ffe75a9. It is a pre-1.0 release, and
     * the project states that it is not a ready-to-integrate series product.
     * Every S-CORE statement of this increment is bound to that commit, with
     * one bounded deviation (owner decision of 2026-10-22). The middleware
     * integration layer carries the AEBS signal frames over the S-CORE
     * SOME/IP gateway, which is not in that baseline. That gateway is
     * eclipse-score/inc_someip_gateway at commit
     * d9eac670b7534352749da3d30f52aebf5129f168 (2026-10-27), with no tag. The
     * gateway needs communication 0.5.0 with two patches of the gateway and
     * baselibs 0.2.16 with one. These replace the communication 0.4.0 and
     * baselibs 0.2.12 of v0.9.0. No S-CORE baseline holds that set. The
     * deviation covers these two modules, for every mw::com user on the
     * Linux host, and the gateway with its patched vsomeip 3.6.1. Statements
     * about them are bound to the versions and the commit named here.
     * Everything else stays bound to v0.9.0, among it lifecycle v0.6.1
     * (commit 432c85d91db8bd72a39a61f245eaf119a570b88d) and the assumptions
     * of use of eclipse-score/score v0.7.2 that NEED-MW-004 cites.
     * NEED-MW-004 is read through this deviation. The component assumptions
     * of use of communication are the same in 0.4.0 and 0.5.0:
     * score/mw/com/dependability/safety_analysis/aou.trlc and
     * score/message_passing/dependability/assumed_system/aous.trlc do not
     * change. baselibs' component assumptions of use are the same in 0.2.12
     * and 0.2.16, and the gateway declares none. So SC-MW-009 reviews the
     * integration against the same set.
     * Statements about later releases and open upstream work record the
     * upstream state of 2026-10-28; the trigger of GAP-MW-036 watches it.
     * GAP-MW-036 records the deviation and the trigger to revisit it.
     */
  }
  item asmAutowareApplicationUnchanged : IncrementAssumption {
    doc /*
     * ASM-MW-022: The Autoware application is unchanged; only the adapter
     * binds to S-CORE. The adapter is a common capability of the product
     * line, not a feature.
     */
  }
  item asmMiddlewareBaselineHolds : IncrementAssumption {
    doc /*
     * ASM-MW-023: The middleware baseline of INC-MW-002 to INC-MW-007 holds
     * for the S-CORE variant unless phases 1 to 7 of this increment show
     * otherwise. That baseline covers the concerns, operational context and
     * story, capability classification, needs, requirements, and functional
     * and logical architecture.
     */
  }
  item asmVisualizationApplicationReusedAsHMI : IncrementAssumption {
    doc /*
     * ASM-MW-024: The HMI application of the member product is the AAOS SDV
     * visualization application of INC-AEBS-010. It is reused unchanged in the
     * AAOS SDV guest under its visualization contract. It consumes the
     * signal path read-only and feeds nothing back into the application or
     * the middleware. It is an informational display, not the AEBS driver
     * warning.
     */
  }
  item asmBoundedBenchDemonstration : IncrementAssumption {
    doc /*
     * ASM-MW-025: The runnable proof is a bounded bench demonstration, not a
     * product, fleet or on-road claim. The bench observes the signal path and
     * the HMI read-only and retains the evidence.
     */
  }
  item asmLinuxHostUbuntuThenAutoSD : IncrementAssumption {
    doc /*
     * ASM-MW-026: The Linux host of the first runnable proof is Ubuntu
     * x86_64, where the linux-x86_64 configuration of S-CORE v0.9.0 and
     * Autoware are both supported. Red Hat AutoSD is the target automotive
     * Linux, proven in a second step. S-CORE builds and tests autosd-x86_64
     * upstream, and Autoware would run in an Ubuntu container on it.
     */
  }
  item asmKVMHypervisorWithAAOSSDVGuest : IncrementAssumption {
    doc /*
     * ASM-MW-027: The hypervisor is KVM on the Linux host with the AAOS SDV
     * guest, matching the AAOS-integrated reference member. That member
     * selects middleware androidSDV in its Android guest, hypervisor kvm, and
     * osPlatform linux. The INC-AEBS-010 bench ran its HMI in an AAOS SDV
     * Cuttlefish guest. In this member the AAOS SDV guest holds two VMs, an
     * SDV Core VM and an IVI VM, with the same feature selections (ADR 0025).
     * The Linux host is both the KVM host and the domain that owns the AEBS
     * emergency intervention command path (ASM-MW-028). Therefore, the
     * hypervisor boundary isolates the VMs of the informational HMI guest
     * from the host.
     */
  }
  item asmEmergencyCommandPathStaysOnLinuxHost : IncrementAssumption {
    doc /*
     * ASM-MW-028: The AEBS emergency intervention command path stays inside
     * the Linux host, within the Autoware-based AEBS stack. S-CORE
     * communication does not carry it, and it does not cross the hypervisor
     * boundary to the AAOS SDV guest. This keeps the middleware baseline
     * (ASM-MW-003: the brake command path remains direct from the AEB node to
     * the vehicle command gate, not through the adapter). With KVM
     * (ASM-MW-027), the Linux host is both the hypervisor host and the owner
     * of that path. Therefore, the hypervisor boundary isolates the VMs of
     * the HMI guest from the host. No freedom-from-interference claim is
     * made; REQ-MW-006 (reqIsolateSafetyPath, in development) and GAP-MW-029
     * stay open.
     */
  }

  item gapHMITransportUnselected : IncrementGap {
    doc /*
     * GAP-MW-031: This framing slice does not select the transport that
     * carries AEBS signals from S-CORE on the Linux host into the AAOS SDV
     * guest. That transport crosses the domain boundary through the
     * hypervisor. The realization slice selects and pins it. Phase 8 selects it
     * (hmiTransportSelection): SOME/IP into the SDV Core VM of the guest,
     * then Data Tunnel to its IVI VM (ADR 0025).
     *
     * Withdrawn at the baseline decision: the transport is selected and pinned, so the
     * item no longer holds. The record stays so the selection comment keeps
     * its subject.
     */
    attribute :>> disposition = LifecycleDisposition::invalidated;
  }

  /* Qualified references to the reused targets of the two-domain framing
   * (no restatement of their content). */
  dependency linuxHostAssumptionOnLinuxVariant
    from asmLinuxHostUbuntuThenAutoSD to DE4SDV_SDVPlatformStack::LinuxPlatform;
  dependency hypervisorAssumptionOnKVMVariant
    from asmKVMHypervisorWithAAOSSDVGuest to DE4SDV_SDVPlatformStack::KVMHypervisor;
  dependency guestTopologyAsInAAOSIntegratedConfiguredMember
    from asmKVMHypervisorWithAAOSSDVGuest to DE4SDV_MiddlewareVariabilityConfiguration::MiddlewareAutowareAAOSSDVConfiguredMember;
  dependency hmiApplicationReusesVisualizationApplication
    from asmVisualizationApplicationReusedAsHMI to DE4SDV_AEBSVisualizationPhysicalSoftwareRealization::JavaCenterDisplayApplication;
  dependency speedPathUsesReferenceVehicleSpeedSource
    from scoreMiddlewareScope::referenceVehicleSpeedPathInScope to DE4SDV_MiddlewarePhysicalSoftwareRealization::COVESAVehicleSpeedSemanticSource;
  dependency speedPathLikeForLikeWithAAOSSDVRealization
    from scoreMiddlewareScope::referenceVehicleSpeedPathInScope to DE4SDV_MiddlewarePhysicalSoftwareRealization::physicalSoftware;
  dependency emergencyPathAssumptionOnProtectedPathIndependence
    from asmEmergencyCommandPathStaysOnLinuxHost to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::protectedEmergencyCommandPathIndependence;

  concern scoreRealizationCoverageConcern : ProductLineCapabilityClassificationConcern {
    doc /*
     * Product-line engineers, system architects and open-source reviewers need
     * realized and open Eclipse S-CORE components visible, classifying
     * EclipseSCORE by realization coverage, not variant name. This shows which
     * of the six middleware components Eclipse S-CORE realizes for the
     * EclipseSCORE variant and which stay open. It also supports a
     * like-for-like comparison with the INC-MW-008 AAOS SDV realization over
     * the same reference vehicle-speed signal.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern hmiDomainBoundaryConcern : PhysicalContextExchangeConcern {
    doc /*
     * Vehicle occupants need the HMI to show the AEBS state the AEBS
     * stack produced. System architects, safety experts and verification
     * engineers need the HMI path to be one-way and read-only across the
     * domain and hypervisor boundary. The AEBS signals flow from S-CORE on
     * the Linux host into the AAOS SDV guest. Nothing flows back into the
     * Autoware application or the middleware.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  concern twoDomainMemberRepresentationConcern : ProductLineConfigurationConcern {
    doc /*
     * Product-line engineers, system architects and open-source reviewers need
     * the product model's variation structure to represent the two-domain
     * member product. Each execution domain needs its own operating system,
     * middleware and hypervisor selection. That representation must not change
     * what the existing members are.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  item scoreMiddlewareBaselineDecision011 : IncrementBaselineDecision {
    doc /*
     * BL-MW-011-P12. The baseline of INC-MW-011 accepts the demonstrated
     * S-CORE path with the bounded evidence of the retained windows. In that
     * path, the Autoware-based AEBS stack runs on the Linux host. S-CORE
     * mw::com carries its frames to the S-CORE SOME/IP gateway, which sends
     * them over SOME/IP into the SDV Core VM. Data Tunnel then carries them
     * into the IVI VM, where the read-only visualization app renders them. In
     * the retained windows, the phase-10 verification case for byte identity
     * and in-order delivery of the required frames passes. The AEBS arc
     * MONITORING, WARNING, INTERVENTION, RELEASED runs on camera.
     *
     * Six known limits are accepted and remain open in this baseline:
     * - the AEBS velocity input that does not pass through the middleware
     *   (GAP-MW-033);
     * - the Eclipse S-CORE assumptions of use (GAP-MW-034);
     * - in-order delivery that REQ-MW-014 does not guarantee by design
     *   (GAP-MW-037);
     * - the start-order and pair-restart consequences the owner already
     *   accepted (GAP-MW-043);
     * - the missing host-to-guest time synchronization that the bench
     *   compensates for (GAP-MW-045);
     * - the absent restart of the SOME/IP broker and its stack (GAP-MW-048).
     *
     * Six items are deferred to a later slice or to upstream:
     * - the unreleased S-CORE gateway (GAP-MW-036);
     * - the evidence of record for the AAOS SDV SOME/IP path (GAP-MW-038);
     * - the S-CORE behaviours of GAP-MW-039 to GAP-MW-042;
     * - the verification environment model (GAP-MW-044);
     * - host port isolation (GAP-MW-046);
     * - the vsomeip version skew (GAP-MW-047).
     *
     * Two items are withdrawn because they no longer hold. Phase 8 selected
     * and pinned the transport (GAP-MW-031). The one-process adapter built and
     * ran on the benchmark Linux host (GAP-MW-035). GAP-MW-030 and GAP-MW-032
     * left the model. Phase 8 recorded the realization coverage that
     * GAP-MW-030 asked for. Phase 9 expressed the two execution domains that
     * GAP-MW-032 said the product model could not. The platform stack now
     * carries a main side and a guest side, and both configured products
     * select them.
     *
     * No production-HMI, safety, ASIL, certification, compliance or
     * homologation claim follows from this baseline. The display is an
     * informational instrument; the warning, braking and lifecycle states are
     * coordinator outputs, not native Autoware AEB decisions.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  view scoreMiddlewareFramingView {
    viewpoint selectedFramingViewpoint : IncrementFramingViewpoint {
      frame scoreRealizationCoverageConcern;
      frame hmiDomainBoundaryConcern;
      frame twoDomainMemberRepresentationConcern;
    }

    expose DE4SDV_MiddlewareSCOREFraming::*;
    render asTreeDiagram;
  }
}

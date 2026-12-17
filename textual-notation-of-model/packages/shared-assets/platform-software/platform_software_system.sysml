// Living Level 2 vehicle platform-software and base-services system root (ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-001..010 (BL-MW-010-P12,
// commit b8170f69) and INC-MW-011 (BL-MW-011-P12, PR #462) anchored at tag
// baseline/pre-mbple-consolidation-2026-12 (commit 1ff71fdc) and
// configuration-management/baselines/bl-mw-010-p12.md and bl-mw-011-p12.md.
// Retained verdicts stay bound to their executed pre-refactor commits; no fresh
// runtime execution is claimed here.

package DE4SDV_VehicleBaseServicesSystem {
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_ProductLine::DeferredProductLineScope;
  private import DE4SDV_ProductLine::ProductLineFeatureCandidate;

  part def VehicleBaseServicesSystem {
    doc /*
     * Level 2 black-box vehicle platform-software and base-services root.
     * It separates reusable vehicle base services from concrete middleware
     * stacks and execution substrates.
     */
  }

  part vehicleBaseServicesSystem : VehicleBaseServicesSystem {
    doc /*
     * Reference usage of VehicleBaseServicesSystem for living traceability.
     */
  }

  // Feature-model delta and deferred product-line scope carried forward from
  // middleware classification. Core capabilities remain common by default.

  part hmiGuestExecutionDomain : ProductLineFeatureCandidate {
    doc /*
     * Optional guest execution domain carrying AAOS SDV and the HMI display
     * under KVM. Concrete feature selections live in the PLEML feature model.
     */
  }

  part safetyPathDecision : DeferredProductLineScope {
    doc /*
     * Safety-path architecture choice between a certified middleware partition
     * and a direct command path. Criteria remain deferred under GAP-MW-029.
     */
  }

  part securityTrustBoundary : DeferredProductLineScope {
    doc /*
     * Trust-boundary definition for authenticated service binding across host
     * and guest domains. Details remain deferred under GAP-MW-012.
     */
  }

  // Living assumptions governing platform software and middleware integration.

  item asmADASApplicationUnchanged : IncrementAssumption {
    doc /*
     * ASM-MW-005 and ASM-MW-022: the ADAS application stays unchanged. Only
     * the adapter binds to the selected middleware stack.
     */
  }

  item asmSCOREBaselinePinned : IncrementAssumption {
    doc /*
     * ASM-MW-021: Eclipse S-CORE v0.9.0 is the pinned baseline:
     * eclipse-score/reference_integration tag v0.9.0, commit
     * 71b00dda29e73433064f0b2536e916099ffe75a9. It is pre-1.0 software, not
     * a series-ready product. One bounded deviation applies (owner decision
     * 2026-10-22). The AEBS HMI frame path uses eclipse-score/inc_someip_gateway
     * at commit d9eac670b7534352749da3d30f52aebf5129f168 (no tag). The gateway
     * needs communication 0.5.0 with two patches of the gateway and
     * baselibs 0.2.16 with one, plus patched vsomeip 3.6.1. Everything else stays bound
     * to v0.9.0, including lifecycle v0.6.1
     * (commit 432c85d91db8bd72a39a61f245eaf119a570b88d). GAP-MW-036 tracks this
     * deviation and its revisit trigger.
     */
  }

  item asmHMIReusedReadOnly : IncrementAssumption {
    doc /*
     * ASM-MW-024: the HMI display consumes AEBS signals read-only in the AAOS
     * SDV guest. It sends no application data back to the host. It is an
     * informational display, not the AEBS driver warning.
     */
  }

  item asmBoundedBenchProof : IncrementAssumption {
    doc /*
     * ASM-MW-025: retained middleware evidence proves bounded bench behavior
     * only. It makes no product, fleet, safety, security, or compliance claim.
     */
  }

  item asmLinuxHostAndKVMGuest : IncrementAssumption {
    doc /*
     * ASM-MW-026 and ASM-MW-027: the reference host runs Linux with KVM.
     * The AAOS SDV guest hosts the SDV Core and IVI virtual machines.
     */
  }

  item asmEmergencyCommandPathDirect : IncrementAssumption {
    doc /*
     * ASM-MW-028: the AEBS emergency command stays on the Linux host. It does
     * not traverse middleware communication or the AAOS SDV guest.
     */
  }

  item <'ASM-MW-029'> asmFrameAssemblerAndIngressReusedUnchanged : IncrementAssumption {
    doc /*
     * The AEBS frame assembler on the host and the visualization ingress in
     * the IVI guest stay unchanged. The adapter is the sole assembler client.
     */
  }

  item <'ASM-MW-030'> asmHostAndGuestClocksAgree : IncrementAssumption {
    doc /*
     * While the layer runs, the Linux host and AAOS SDV IVI VM system clocks
     * differ by less than 20 ms, and neither clock is stepped. The frame
     * assembler stamps frames on the host clock, and the relay takes phase
     * start on the IVI VM clock. Before each session, auto_time and
     * auto_time_zone stay off. A two-way time exchange with host chrony sets
     * the IVI clock and measures offset and half-RTT uncertainty at session
     * start and end. Both host chrony and the relay log CLOCK_REALTIME minus
     * CLOCK_MONOTONIC clock steps. Any run whose measured offset plus
     * uncertainty is not below 20 ms, or where either clock steps, is void.
     * That 20 ms bound keeps the GAP-MW-045 band below half of the 100 ms
     * frame period (REQ-MW-019).
     */
  }

  item <'ASM-MW-031'> asmOneROS2EnvironmentOnHost : IncrementAssumption {
    doc /*
     * Every ROS 2 process on the Linux host outside the layer runs in the one
     * ROS 2 environment of adapterAbortConditions. Every host process uses
     * ROS 2 Humble, rmw_cyclonedds_cpp, one ROS_DOMAIN_ID, one CYCLONEDDS_URI,
     * and one participant index range. Humble matters because Gid is 24 bytes
     * in Humble versus 16 bytes in Iron and Jazzy. Guest-isolation findings
     * extend beyond the layer only while this assumption holds.
     */
  }

  item <'ASM-MW-032'> asmAAOSSDVPathKeepsOrderAndBytes : IncrementAssumption {
    doc /*
     * Inside the AAOS SDV guest, the SOME/IP broker and Data Tunnel preserve
     * frame byte order and payload bytes.
     */
  }

  // Living open gaps from BL-MW-010-P12 and BL-MW-011-P12.

  item <'GAP-MW-012'> gapSecurityTrustBoundaryOpen : IncrementGap {
    doc /*
     * The security trust boundary for authenticated service binding across
     * host and guest domains stays undefined. No security claim is made.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-025'> gapAdapterProviderBindingOpen : IncrementGap {
    doc /*
     * Production provider binding for the AAOS SDV adapter chain stays open.
     * Retained evidence BL-MW-010-P12 covers the bounded bench path only.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-026'> gapCrossDomainTransportOpen : IncrementGap {
    doc /*
     * Production transport between an Android KVM guest and Linux ROS 2 stays
     * open. Retained BL-MW-010-P12 evidence used a bounded TCP bridge.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-027'> gapFullAutowareStackProvenanceOpen : IncrementGap {
    doc /*
     * Full Autoware stack provenance on the AAOS SDV path stays open.
     * Retained E-MW-013 observed one Autoware velocity converter consumer.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-028'> gapLifecycleUpdateReversePathOpen : IncrementGap {
    doc /*
     * Full lifecycle transition ordering, update coordination, and reverse
     * status paths remain deferred beyond BL-MW-010-P12.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-029'> gapSafetyPathIsolationCriteriaOpen : IncrementGap {
    doc /*
     * Failure-containment and isolation criteria for the emergency braking
     * path remain undefined. No safety or freedom-from-interference claim.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-033'> gapSCORESpeedTopicOwnershipOpen : IncrementGap {
    doc /*
     * Ownership of the non-middleware speed topic feeding the AEB node stays
     * open for safety review alongside the S-CORE speed topic names.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-MW-034'> gapSCOREAssumptionsOfUseOpen : IncrementGap {
    doc /*
     * Integrator-side Eclipse S-CORE assumptions of use stay open: POSIX
     * conformance, supplier checks, post-init allocation, and safety review.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-MW-036'> gapSCOREGatewayOutsideReleasedBaseline : IncrementGap {
    doc /*
     * The SOME/IP gateway pins eclipse-score/inc_someip_gateway outside the
     * released v0.9.0 baseline. Revisit once upstream releases fixes.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-037'> gapInOrderFrameDeliveryNotGuaranteed : IncrementGap {
    doc /*
     * End-to-end in-order AEBS frame delivery is observed on the bench, not
     * guaranteed by the underlying SOME/IP and guest transport stack.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-MW-038'> gapSOMEIPStackOnAAOSGuestUntested : IncrementGap {
    doc /*
     * Formal evidence for the SOME/IP stack and cleartext HTTP/2 Data Tunnel
     * inside the AAOS SDV guest remains deferred.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-039'> gapLoLaReturnsStoredSamplesOnSubscription : IncrementGap {
    doc /*
     * A new LoLa subscription can deliver stored samples from before
     * subscription start. The adapter and relay must discard stale samples.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-040'> gapGatewaydOnlyRestartCorruptsPayloads : IncrementGap {
    doc /*
     * Restarting gatewayd alone without someipd corrupts bridged payloads.
     * Bench orchestration must restart both gateway processes as a pair.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-041'> gapLoLaAbortOnSubscribedProxyDestruction : IncrementGap {
    doc /*
     * Destroying an active subscribed LoLa proxy aborts the process. Adapter
     * shutdown sequencing stays constrained until upstream resolves this.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-042'> gapSomeipdKeepsLocalOffers : IncrementGap {
    doc /*
     * Stopping gatewayd leaves local SOME/IP offers active in someipd until
     * both gateway daemons stop together.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-043'> gapGatewayFailureStopsAdapterWithNoRestart : IncrementGap {
    doc /*
     * A gateway failure aborts the adapter and interrupts the speed path
     * without automatic restart supervision.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-MW-045'> gapPhaseStartDiscardBand : IncrementGap {
    doc /*
     * Clock offset between host and IVI guest leaves a bounded discard margin
     * around each HMI subscription start.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item <'GAP-MW-046'> gapHostPortIsolationNotAuthored : IncrementGap {
    doc /*
     * Host firewall rules blocking guest access to host DDS ports and port
     * 4721 remain a bench setup step, not a product security policy.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-047'> gapReferenceStackVsomeipSkewUntested : IncrementGap {
    doc /*
     * Long-running SD offer renewal and vsomeip version skew between host
     * someipd and the guest stack remain untested.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-MW-048'> gapSOMEIPBrokerAndStackNotRestarted : IncrementGap {
    doc /*
     * Recovery from an AAOS SDV SOME/IP broker or stack crash requires a
     * guest reboot rather than autonomous in-guest restart.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
}

# E/E vehicle-network timing increment (`INC-EE-002`)

[INC-EE-001](ee-architecture-increment.md) (`BL-EE-001-P11`) established
functional driving-command carriage (within an unloaded 50 ms virtual-clock
bound under `REQ-EE-005`), transit integrity, isolation and stop response on a
four-node zonal vehicle network with zero competing traffic and a single-host
monotonic clock, and held reference vehicle-network admission until a
productive E/E simulation covers Ethernet timing, latency and jitter budgets,
clock synchronization, traffic shaping and competing network load, sensor
feedback and closed-loop driving, and the safety-path containment choice (with
product-line scope change control under ADR 0014). This increment frames the
timing, Ethernet traffic shaping and node clock-synchronization rung toward
that admission for one configuration on that zonal vehicle network between the
central computer and an actuation ECU on CAN.

**Status: Phase 0 framing, proposal.** No Phase 1 engineering concerns,
architecture, implementation, testbed run, hardware timing claim, safety
claim, compliance claim or product-line admission exists in this slice.

## Authoritative frame

- [SysML framing model](../../textual-notation-of-model/packages/features/ee/ee_network_timing_framing.sysml):
  `INC-EE-002`, its engineering question, charter, scope, assumptions, open
  gaps and boundary concern.
- [Preceding baseline (`INC-EE-001`)](ee-architecture-increment.md):
  the four-node zonal topology, command-frame format and `BL-EE-001-P11`
  baseline decision that this increment builds on.
- [Syside framing review view](../../textual-notation-of-model/packages/features/ee/VIEWS.md):
  the generated model review artifact, not a runtime architecture claim.
- [Upstream provenance](../../textual-notation-of-model/packages/features/ee/upstream.md):
  the shared E/E folder upstream provenance and contact record.

Orkun Yilmaz owns the increment. One identity (`INC-EE-002`) covers phases 0
to 11. A readiness probe comes before the architecture rests on what it tests,
and later phases wait for a further decision of the owner.

## The engineering question

> When competing background traffic shares the Ethernet backbone of the zonal
> vehicle network between the central computer and an actuation ECU on CAN, do
> Ethernet traffic shaping on the backbone and zone-controller route together
> with node clock synchronization across the four compute nodes keep the
> driving command's end-to-end latency and jitter within explicit bounded
> budgets on both the zone-controller route and the direct link under
> concurrent backbone load, while preserving the command-detection, isolation
> and more than 200 ms of simulation time stop-response properties of
> INC-EE-001 (REQ-EE-001 to REQ-EE-010)? The model asks no competing-load
> latency or jitter budget (REQ-EE-005 sets only an unloaded 50 ms
> virtual-clock carriage bound), no competing-load isolation and no node clock
> synchronization of the vehicle network. Phase 5 derives the requirements of
> this increment from Phase 4 stakeholder needs and from the INC-EE-001
> command-path properties. A measured pass or fail for each requirement on
> each route under defined competing-load profiles and clock-offset
> conditions, on a software testbed with explicit time-domain boundaries,
> answers this. An unloaded functional run does not.

The increment supports one decision: whether the zonal vehicle network with
Ethernet traffic shaping and node clock synchronization meets its bounded
latency, jitter and competing-load requirements on the software testbed to
advance toward reference vehicle-network admission (leaving closed-loop
driving, sensor feedback, hardware-in-the-loop calibration, safety-path
containment and ADR 0014 scope change control for later increments), requires
named architecture or shaping changes, or does not advance. The decision rests
on executed cases with a pass or a fail for each requirement on each route
under competing load. A fail stays a recorded result and is no reason to
loosen a budget or profile until the network meets it.

## What the increment judges

| In scope | Out of scope |
| --- | --- |
| Reuse of the INC-EE-001 four-node zonal vehicle-network topology (central computer network side, Ethernet backbone, two zone controllers, zone CAN FD buses, direct CAN FD link and actuation ECU) carrying the INC-DRIVING-002 driving command on both routes. | Closed-loop driving with a vehicle simulator such as CARLA through the vehicle network; candidate for a later increment. |
| Defined competing background Ethernet traffic profiles sharing the Ethernet backbone alongside the driving command stream, including bulk burst and steady non-actuation flows across the backbone and non-actuation zone. | Upstream sensor data, such as CAN vehicle speed or perception streams, from ECUs to the central computer; candidate for a later increment. |
| Ethernet traffic shaping and priority separation on the backbone (such as IEEE 802.1Qbv time-aware scheduling, IEEE 802.1Qav credit-based shaping or strict-priority queuing, selected in Phases 6 to 8) compared against an unshaped baseline under the same competing load. | Physical Ethernet PHY, hardware NIC offload, physical CAN bit timing, real microcontroller RTOS execution and hardware-in-the-loop latency calibration; candidate for a later increment. |
| Time synchronization across the vehicle network nodes (such as IEEE 802.1AS / gPTP or bounded per-node clock-offset handling, selected in Phases 6 to 8) and explicit measurement of clock-offset and drift effects on command issue-time validity and end-to-end latency. | Any safety argument, ASIL allocation, freedom-from-interference proof (GAP-MW-029 / gapEESafetyPathArchitecture), compliance, type approval or certification claim. |
| Measured pass or fail verdicts for at most ten requirements (end-to-end latency bound, jitter bound, competing-load isolation, clock-offset resilience, and preserved INC-EE-001 command-detection and 200 ms simulation-time stop-response properties) across both routes on a reproducible software testbed, bound to topology, shaping configuration, load profile, clock configuration and commit revision. | ECU diagnostics and over-the-air software updates through the zone controllers. |
| | Cryptographic message authentication (SecOC/MACsec), key distribution and security hardening. |
| | Fail-operational zone or backbone redundancy, zone-loss failover and vehicle sleep and wake power modes. |
| | Multiple E/E topologies and governed product-line variability admission (ADR 0014 change control stays outside this increment). |

## What the framing already records as open

Each point is a gap of the model, in the model's own words.

- **Concrete latency, jitter and clock-skew budgets**
  (`gapEETimingBudgetsNotSet`). INC-EE-001 REQ-EE-005 fixes a coarse 50 ms
  nominal virtual-clock carriage bound without competing traffic and sets no
  jitter or clock-skew bound. No model requirement states concrete end-to-end
  latency, jitter or clock-offset limits for a driving command under competing
  load. Phase 5 derives explicit latency, jitter and clock-offset budgets with
  explicit time-domain bindings.
- **Ethernet traffic-shaping mechanism and load classes**
  (`gapEETimingShapingMechanismOpen`). Which System 1 Ethernet traffic-shaping
  discipline governs the backbone (IEEE 802.1Qbv time-aware gating, IEEE
  802.1Qav credit-based shaping or strict-priority queuing with VLAN priority
  classes) and how competing background traffic classes are parameterized is
  open for Phases 6 to 8.
- **Node clock-synchronization mechanism**
  (`gapEETimingClockSyncModelOpen`). Whether System 1 node clock
  synchronization across the four compute nodes relies on IEEE 802.1AS / gPTP
  or bounded per-node clock-offset tolerance is open for Phases 6 to 8; how
  the Linux host testbed emulates or runs that synchronization belongs to the
  readiness probe and Phase 10 bench selection.
- **Testbed orchestration path** (`gapEETimingTestbedOrchestrationOpen`).
  Whether the System 2 bench runs through vxedge vehicle up (subject to vxedge
  all-container and TSN gateway readiness as documented in the folder upstream
  record) or extends DE4SDV's Linux namespace harness (veth, tc queuing
  disciplines or OVS, linuxptp or container clock-offset controls, and vxcan)
  is open until the host readiness probe and Phase 10 bench selection.
- **Host scheduling jitter without PREEMPT_RT**
  (`gapEETimingHostJitterAndPreemptRt`). Standard cloud VM kernels without
  PREEMPT_RT and without hardware NIC timestamping add host scheduling noise
  that can obscure sub-millisecond shaping effects. How the measurement
  criteria and System 2 testbed separate host-noise outliers from
  queuing-discipline latency (such as paired unshaped control versus shaped
  treatment and kernel SO_TIMESTAMPING) is open for Phase 5 measurement
  criteria, the host readiness probe and Phase 10.
- **Reference vehicle-network admission boundary**
  (`gapEETimingReferenceAdmissionOpen`). Meeting software-testbed timing,
  shaping and clock-sync criteria in INC-EE-002 leaves closed-loop driving,
  CAN sensor feedback, hardware-in-the-loop calibration, safety-path
  containment (gapEESafetyPathArchitecture) and governed product-line scope
  admission (ADR 0014) outside this increment; reference vehicle-network
  admission stays open for the owner decision after INC-EE-002 and follow-up
  increments.

## Boundaries

The timed zonal vehicle network is a proposed **System 1** subject extending
the `INC-EE-001` topology with Ethernet traffic shaping on the backbone and
node egress interfaces, competing-load separation and node clock
synchronization across the four compute nodes down to the actuation ECU on
CAN, with no freedom-from-interference claim. Three parts of **System 1** sit
outside its boundary and none is an enabler: the driving-command source on the
central computer, the Eclipse S-CORE path carrying the command to the vehicle
network, and the external vehicle-domain applications generating background
Ethernet traffic. The Linux software testbed, its host, competing background
traffic generators, timestamp probes, clock-offset controls, command-stream
replay, fault injection, records and evaluators are **System 2** enablers, not
vehicle features. Testbed orchestration is chosen after a readiness probe;
this framing selects none.

Every measured latency and jitter figure belongs to the software testbed on
its host kernel, never to production automotive Ethernet hardware, hardware
PTP clocks or MCUs. No safety argument, freedom-from-interference proof,
compliance or product-line admission follows from this framing.

## Next obligation and execution limits

Use the Method Check of the reviewed pull request to select the next
obligation, not the phase number alone. The owner decided on 2026-11-30 to
start `INC-EE-002` and frame it now (Phase 0 only); later phases and any
readiness probe wait for a further decision of the owner. The next model
obligation is **Phase 1**: framing non-boundary SAF stakeholder concerns
covering each in-scope question of this increment
(`incrementHasNonBoundaryConcern`).

Before any paid cloud readiness probe or campaign, refresh the regional price,
the capacity and the available credit, obtain the owner's authorization, and
verify bounded shutdown with evidence export first. Starting this increment
launches no compute and authorizes no spend.

## Check the framing change

Run `sysand sync`, `python scripts/check_repo.py`, `python
scripts/smoke_test.py` and `python -m pytest
tests/test_ee_network_timing_framing.py
tests/test_views_per_phase.py
tests/test_concern_docs_name_their_holders.py -q`. These are repository and
lexical checks, not SysML semantic validation and not runtime verification.
Use `python scripts/validate_sysml.py` where a licensed validator is
available, or request **Privileged Syside Validation** on the reviewed head.
The framing view and its published diagram come from that Syside run.

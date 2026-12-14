# E/E vehicle-network timing increment (`INC-EE-002`)

> **Historical baseline record (`BL-EE-002-P11`).** Living E/E vehicle-network
> engineering now consolidates `INC-EE-001` and `INC-EE-002` under
> `textual-notation-of-model/packages/shared-assets/ee-vehicle-network/` and
> `textual-notation-of-model/packages/shared-assets/verification/ee_verification.sysml`
> (ADR 0029, ADR 0030). Original Phase 0, 3, 9, and 11 increment records stay
> preserved at tag `baseline/pre-mbple-consolidation-2026-12` (commit
> `1ff71fdc`) and commit `eb23f669`.

[INC-EE-001](ee-architecture-increment.md) (`BL-EE-001-P11`) established
functional driving-command carriage, transit integrity, isolation and stop
response on a four-node zonal vehicle network. That baseline ran with zero
competing traffic, a single-host monotonic clock, and an unloaded 50 ms
virtual-clock bound under `REQ-EE-005`. It held reference vehicle-network
admission until a productive E/E simulation covers Ethernet timing, latency
and jitter budgets, and clock synchronization. That simulation also covers
traffic shaping and competing network load, sensor feedback and closed-loop
driving, and the safety-path containment choice. That admission also includes
product-line scope change control under ADR 0014. This increment frames the
timing, Ethernet traffic shaping and node clock-synchronization rung toward
that admission, for one configuration. It applies to that zonal vehicle
network between the central computer and an actuation ECU on CAN.

**Status: baselined (Phase 11).** The baseline decision
(`eeNetworkTimingBaselineDecision`, `BL-EE-002-P11`, owner decision of
2026-12-06) accepts the increment deliverables as a candidate. Those
deliverables are the Phase 0 to 10 model (`EE-CONFIG-002`), the
pure-SysML-projected bench at `eb23f669`, and retained campaign
`ee-timed-c2-20261206`. Campaign `ee-timed-c2-20261206` produced 24/24 runs
and 13/13 `pass` verdicts (`VC-EE-011` to `VC-EE-023`). The decision advances
this candidate toward reference admission and does not admit it to the product
line; see [Baseline (Phase 11)](#baseline-phase-11). No operational
validation, hardware timing, safety, compliance or product-line admission is
claimed.

## Authoritative frame

- [Baseline record (`BL-EE-002-P11`)](../../configuration-management/baselines/bl-ee-002-p11.md):
  accepted `INC-EE-002` baseline decision, `EE-CONFIG-002` configuration,
  evidence summary, and pointer to the archived Phase 0 to 11 model at commit
  `1ff71fdc`.
- [Living E/E vehicle-network system model](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_system.sysml):
  living System 1 root, assumptions, open gaps, and shared ISO 42010 concerns.
- [SysML operational context](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_operational_context.sysml):
  the Phase 2 operational context of the timed zonal vehicle network and its
  story of five scenarios (`SC-EE-008` to `SC-EE-012`).
- [SysML stakeholder needs and requirements](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml):
  Phase 4 stakeholder needs (`NEED-EE-004` to `NEED-EE-007`) and planned
  stakeholder reviews (`SC-EE-013` to `SC-EE-016`). It also holds Phase 5
  requirements (`REQ-EE-011` to `REQ-EE-023`), derivations and table views.
- [SysML functional architecture](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_functional_architecture.sysml):
  Phase 6 functions, flows, actuation states, conceptual boundary interfaces,
  requirement allocations and five review views.
- [SysML logical architecture](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_logical_architecture.sysml):
  Phase 7 logical decomposition into five elements, ten connections, seven
  function allocations and three review views.
- [Vehicle physical architecture](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml):
  `VehicleEERealization` owns `centralComputer` and the network assembly.
  It binds the network role `eeCentralComputer` to that computer. The vehicle
  assigns the identity recorder, gateway, background traffic and clock
  services to it. This placement selects no board or runtime.
- [Platform software](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml):
  The platform owns the central OS and middleware, three embedded runtimes,
  local clocks, a monotonic timer and device access. The vehicle assigns each role to
  its node. A dependency identifies the client of each platform service.
  The bench hashes the platform source under `REQ-EE-023`.
- [SysML physical E/E realization](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_physical_ee_realization.sysml):
  The network owns two zone controllers, the actuation ECU and four links.
  It defines the central computer's network ports and references that role.
  The timed bench follows the composed network, not the standalone view usage.
  Its manifests keep `eeCentralComputer` and the short names
  `eeOtherZoneController` and `eeOtherZoneCANFDBus`. The non-actuation
  controller carries competing traffic, not commands. Its CAN FD bus is idle.
  The two zone names describe roles, not physical locations.
- [SysML physical software realization](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_physical_software_realization.sysml):
  `CentralComputerNetworkSoftware` covers only the network services and
  adapter on the central computer. Its S-CORE reference binds to the same
  middleware that the platform connects to the central OS. This binding
  applies to the reference network, not every product.
  In the timed bench, the actuation zone gateway follows
  Ethernet time and sends CanTSyn on the zone bus. The non-actuation
  controller follows Ethernet time only. The actuation ECU follows CanTSyn
  on the selected zone or direct link.

  `VehiclePhysicalSystem` owns `actuationSoftware`. The network references
  that application. Both use the same ECU runtime. The application checks
  command age against synchronized time and detects absence with a separate
  monotonic timer. Only the application supplies actuator set-points.
  The application definition stays with the network interface contracts.
  It has its own software realization root. The vehicle assigns its command
  supervisor to the actuation ECU. The network assigns the CanTSyn client
  to that ECU.
  For the vehicle candidate, the actuation zone supplies time to the
  central computer, the other zone and the actuation ECU. This proposal
  does not change the direction of the bench packets. See
  [the clock roles and admission conditions](../architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md#middleware-and-clock-roles).
  The reference topology does not prescribe a product layout or custom HAL.
  The historical placements below describe the executed baseline only.
- [SysML variability and configuration](../../configuration-management/baselines/bl-ee-002-p11.md):
  Phase 9 configured product (`EE-CONFIG-002`), reusing
  `DriverAssistanceVisionPilotSCOREReference`, central-layer bindings,
  Phase 8 traces, inherited product gaps and two review views.
- [SysML verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/ee_verification.sysml):
  Phase 10 verification cases (`VC-EE-011` to `VC-EE-023`) and System 2 timed
  bench deployment model. Also holds 26 retained evidence records
  (`EVID-EE-020` to `EVID-EE-045`), assurance structure and two review views.
- [Retained evidence bundle (`ee-timed-c2-20261206`)](../../implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/README.md):
  verdicts, 24-run metrics, inspection and reproduction records, and 443 raw
  archive SHA-256 digests at commit `eb23f669`.
- [Preceding baseline (`INC-EE-001`)](ee-architecture-increment.md):
  the four-node zonal topology, command-frame format and `BL-EE-001-P11`
  baseline decision that this increment builds on.
- [Living E/E views](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/VIEWS.md):
  the generated model review artifact, not a runtime architecture claim.
- [Upstream provenance](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/upstream.md):
  the shared E/E folder upstream provenance and contact record.

Orkun Yilmaz owns the increment. One identity (`INC-EE-002`) covers phases 0
to 11. A readiness probe comes before the architecture rests on what it tests,
and later phases wait for a further decision of the owner.

## The engineering question

> Competing background traffic shares the Ethernet backbone of the zonal
> vehicle network between the central computer and an actuation ECU on CAN. Do
> backbone and zone-controller Ethernet traffic shaping and node clock
> synchronization across the four compute nodes bound driving-command
> end-to-end latency and jitter? Do they keep them within explicit bounded
> budgets on both the zone-controller route and the direct link under
> concurrent backbone load? Do they also preserve INC-EE-001
> command-detection, isolation and more than 200 ms of simulation time
> stop-response properties (REQ-EE-001 to REQ-EE-010)? The model asks no
> competing-load latency or jitter budget; REQ-EE-005 sets only an unloaded
> 50 ms virtual-clock carriage bound. It also asks no competing-load isolation
> and no node clock synchronization of the vehicle network. Phase 5 derives
> the requirements of this increment from Phase 4 stakeholder needs and from
> the INC-EE-001 command-path properties. A measured pass or fail for each
> requirement on each route under defined competing-load profiles and
> clock-offset conditions answers this. Those runs use a software testbed with
> explicit time-domain boundaries. An unloaded functional run does not answer
> this.

The increment supports one decision: whether the timed zonal vehicle network
advances toward reference vehicle-network admission. The other options are
requiring named architecture or shaping changes, or not advancing. Advancing
requires meeting bounded latency, jitter and competing-load requirements on
the software testbed using Ethernet traffic shaping and node clock
synchronization. Later increments keep closed-loop driving, sensor feedback,
hardware-in-the-loop calibration, safety-path containment and ADR 0014 scope
change control. The decision rests on executed cases with a pass or a fail for
each requirement on each route under competing load. A fail stays a recorded
result and is no reason to loosen a budget or profile until the network meets
it.

## What the increment judges

| In scope | Out of scope |
| --- | --- |
| Reuse of the INC-EE-001 four-node zonal vehicle-network topology carrying the INC-DRIVING-002 driving command on both routes. That topology comprises the central computer network side, Ethernet backbone, two zone controllers, zone CAN FD buses, direct CAN FD link and actuation ECU. | Closed-loop driving with a vehicle simulator such as CARLA through the vehicle network; candidate for a later increment. |
| Defined competing background Ethernet traffic profiles sharing the Ethernet backbone alongside the driving command stream. Profiles include bulk burst and steady non-actuation flows across the backbone and non-actuation zone. | Upstream sensor data, such as CAN vehicle speed or perception streams, from ECUs to the central computer; candidate for a later increment. |
| Ethernet traffic shaping and priority separation on the backbone, compared against an unshaped baseline under the same competing load. Phases 6 to 8 select the mechanism, such as IEEE 802.1Qbv time-aware scheduling, IEEE 802.1Qav credit-based shaping or strict-priority queuing. | Physical Ethernet PHY, hardware NIC offload, physical CAN bit timing, real microcontroller RTOS execution and hardware-in-the-loop latency calibration; candidate for a later increment. |
| Time synchronization across the vehicle network nodes, selected in Phases 6 to 8 (such as IEEE 802.1AS / gPTP or bounded per-node clock-offset handling). Scope also includes explicit measurement of clock-offset and drift effects on command issue-time validity and end-to-end latency. | Any safety argument, ASIL allocation, freedom-from-interference proof (GAP-MW-029 / gapEESafetyPathArchitecture), compliance, type approval or certification claim. |
| Measured pass or fail verdicts for at most thirteen requirements across both routes on a reproducible software testbed. Verdicts cover end-to-end latency bound, jitter bound, competing-load isolation, clock-offset resilience, and preserved INC-EE-001 command-detection and 200 ms simulation-time stop-response properties. Each verdict binds to topology, shaping configuration, load profile, clock configuration and commit revision. | ECU diagnostics and over-the-air software updates through the zone controllers. |
| | Cryptographic message authentication (SecOC/MACsec), key distribution and security hardening. |
| | Fail-operational zone or backbone redundancy, zone-loss failover and vehicle sleep and wake power modes. |
| | Multiple E/E topologies and governed product-line variability admission (ADR 0014 change control stays outside this increment). |

## Concerns (Phase 1)

A verdict is only useful if it answers the questions of the people who rely on
it. Phase 1 names those questions: one concern per question of the in-scope
items, held by the parties whose interest it states. The vehicle occupants and
the road users hold their own concern beside the engineering roles. Each
concern is typed by the SAF concern that asks its question, and its text names
the view of a later phase that answers it. The framing viewpoint frames all
seven, and a view of a later phase that answers a concern frames it as well.

- **The timed driving command, operational part:** `eeTimedVehicleCommandConcern`.
  The vehicle acts in time on the driving command that its central computer
  gives across the vehicle network, whichever route the command takes. That
  holds even while other vehicle domains share the network with competing
  background traffic. The vehicle applies no untimely or invalid command. No
  hardware timing, safety, freedom-from-interference or product-line admission
  claim follows from it. Operational capability; vehicle occupants and road
  users. Answered by the operational story of Phase 2.
- **Competing background traffic at the boundary:** `eeCompetingLoadExchangeConcern`.
  Which external vehicle-domain applications exchange competing non-safety
  background traffic across the system boundary alongside the driving command.
  Which conceptual bulk-burst and steady non-safety background traffic flows
  enter the vehicle network and leave toward their non-actuation destination.
  Those background flows stay separate from the actuation output to the
  vehicle, with no freedom-from-interference claim. System context exchange;
  systems engineers and safety experts. Answered by the system process of
  Phase 6.
- **Clock-offset behavior and timing sequence:** `eeTimingClockBehaviorConcern`.
  The temporal ordering and sequence from driving-command issue through transit
  under competing load to arrival check and actuation response. This includes
  how clock offset and drift affect command issue-time validity, end-to-end
  latency and jitter bounds. It also covers preservation of the
  command-detection and stop-response behavior of `INC-EE-001`, independent of
  the elements and protocols that realize synchronization. No safety argument
  or hardware timing claim follows from it. System process; safety experts and
  systems engineers. Answered by the system process of Phase 6.
- **Reused topology with shaping and synchronization elements:**
  `eeTimedTopologyStructureConcern`. Which physical and software elements
  extend the reused `INC-EE-001` four-node zonal vehicle-network topology to
  provide Ethernet traffic shaping, priority queuing and node clock
  synchronization. It also asks in which internal role each element is used.
  Reference vehicle-network admission stays open beyond this increment.
  Physical structure; system architects and product-line engineers. Answered
  by the physical structure definition of Phase 8.
- **Ethernet traffic shaping along the command path:**
  `eeTrafficShapingPathConcern`. Which internal physical roles exchange the
  driving command alongside competing background flows. The driving command
  enters across the Eclipse S-CORE boundary interface onto either route under
  concurrent backbone load. Those routes are the zone-controller route across
  the shared Ethernet backbone and the direct CAN FD link that bypasses the
  backbone and zone controllers. Competing background flows enter across the
  competing-load boundary interface and leave across the non-actuation
  boundary interface via the backbone and non-actuation zone. It also asks
  where Ethernet traffic shaping and priority separation govern backbone and
  node egress queuing. It also asks whether they keep actuation routes
  isolated from competing traffic and the non-actuation zone free of actuation
  commands. No hardware NIC, PHY or MCU timing claim follows from it. Physical
  internal exchange; system architects and systems engineers. Answered by the
  view of the claimed path in Phase 8.
- **Node clock-synchronization realization across compute nodes:**
  `eeClockSyncAllocationConcern`. Which physical and software element roles
  across the four compute nodes realize the conceptual node
  clock-synchronization and clock-offset-handling roles. It also asks whether
  System 1 synchronization roles stay distinct from System 2 software testbed
  clock controls. No hardware PTP clock, NIC or MCU timing claim follows from
  it. Physical-logical mapping; system architects and systems engineers.
  Answered by the physical-logical mapping of Phase 8.
- **Paired timing verdicts:** `eeTimingVerdictConcern`. A measured pass or fail
  verdict for each requirement on both routes under paired unshaped and shaped
  competing-load profiles and clock-offset conditions. Each verdict binds to
  the topology, shaping configuration, load profile, clock configuration and
  commit revision. Every measured latency and jitter figure holds for the
  software testbed on its host kernel only. Those figures make no hardware
  timing, safety, compliance or reference vehicle-network admission claim.
  Argumentation assurance; product-line engineers and verification engineers.
  Answered by the argumentation assurance view of Phase 10.

The Phase 1 gates check that each concern has native stakeholders and a frame,
and that one concern is not the boundary concern. They do not judge whether
the stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context and story (Phase 2)

Phase 2 draws the boundary that Phase 0 states and does not move it. One
operational context (`eeNetworkTimingOperationalContext`) holds the timed
zonal vehicle network (`EETimedVehicleNetworkSystem`) as a black box. Inside
the timed vehicle network sits the reused `INC-EE-001` zonal topology. Its
reused elements are the network side of the central computer, Ethernet
backbone, two zone controllers and zone CAN FD buses. It also includes the
direct CAN FD link and actuation ECU. Ethernet traffic shaping, priority
queuing and node clock synchronization extend that topology across the four
compute nodes. Around it sit five elements, as System 1 roles only. They
include the driving-command source (`DrivingCommandSource`), the Eclipse
S-CORE path (`SCORECommandAndWarningPath`), and external vehicle-domain
applications offering competing non-safety background traffic
(`VehicleDomainBackgroundTrafficSource`). The subject vehicle
(`SubjectVehicle`) receives only the applied command or stop response and
sends no sensor feedback back. The non-actuation destination
(`NonActuationTrafficDestination`) receives only the carried competing
background traffic, separately from the actuation output, and sends nothing
back. The central computer lies across the boundary. All System 2 enablers
stay in `eeNetworkTimingVerificationEnvironment`.

The operational context imports `DrivingCommand` and
`SCORECommandAndWarningPath` singly from the driver-assistance operational
context. It imports `DrivingCommandSource` singly from the `INC-EE-001`
operational context and declares `CompetingBackgroundTraffic` untyped for
Phase 2. Concrete shaping disciplines, traffic-class parameterization,
clock-synchronization mechanisms and platform allocation wait for Phases 5 to
8.

The story (`timedVehicleNetworkStory`) holds five scenarios binding the timed
vehicle network and all five System 1 context actors:

- `SC-EE-008`: driving-command carriage on the zone-controller route across
  the Ethernet backbone alongside competing background traffic with traffic
  shaping active. Competing traffic stays carried separately to its
  non-actuation destination.
- `SC-EE-009`: driving-command carriage over the direct link that bypasses the
  Ethernet backbone and zone controllers while competing background traffic
  loads the backbone and non-actuation zone.
- `SC-EE-010`: driving-command carriage on the zone-controller route across
  the Ethernet backbone without backbone traffic shaping active. Competing
  background traffic shares the backbone and leaves toward its non-actuation
  destination. The network applies timely valid commands to the vehicle and
  applies no untimely command. When no valid command reaches actuation in
  time, it gives the stop response.
- `SC-EE-011`: operation under node clock synchronization, clock offset or
  drift across the compute nodes alongside competing background traffic on
  either route. It accepts timely valid commands within bounded tolerance and
  applies no untimely command beyond tolerance.
- `SC-EE-012`: command fault, untimely command or link loss under competing
  background traffic on either route. The network applies no invalid or
  untimely command. When no valid command reaches actuation in time, it gives
  the vehicle the stop response.

The context view frames `eeNetworkTimingContextConcern`. The story view frames
`eeNetworkTimingStoryConcern` and the Phase 1 operational concern
`eeTimedVehicleCommandConcern`, which the story answers. No hardware timing,
safety, freedom-from-interference, compliance or product-line admission claim
is made.

## Capability classification (Phase 3)

The increment adds no characteristic that distinguishes member products. Its
[capability classification](../../configuration-management/baselines/bl-ee-002-p11.md)
records no feature candidate and no deferred scope. Core elements are common
by default and get no record.

- **Reused topology and two routes:** one four-node zonal topology for one
  configuration. Multiple E/E topologies and product-line variability admission
  are out of scope (`eeTimingVariabilityOutOfScope`). No member differs by its
  route.
- **Ethernet traffic shaping, competing background traffic and node clock
  synchronization:** design behavior, operational context roles and internal
  timing mechanisms of that one timed vehicle-network candidate. They are not
  selectable member features. Concrete mechanisms stay open for Phases 6 to 8.
- **Driving command, Eclipse S-CORE path and subject vehicle:** the driving
  command comes from `INC-DRIVING-002`. Eclipse S-CORE is a feature of the
  feature model (`eclipseSCORE`). This increment changes no feature and varies
  nothing of the subject vehicle.
- **Timing budgets, faults, verdicts, software testbed and compute targets:**
  end-to-end timing and clock-offset budgets (`gapEETimingBudgetsNotSet`) are
  Phase 5 requirements and constraints that Phase 10 judges. Command faults,
  untimely commands, link loss and the stop response (`SC-EE-012`) are also
  Phase 5 requirements and constraints that Phase 10 judges. Phase 10 System 2
  verdicts and the software testbed stay outside product variability. This
  increment selects no concrete OS, RTOS, NIC, PHY or MCU target from the
  deferred vehicle-target compute family.
- **Scope decisions** (`gapEETimingReferenceAdmissionOpen`): several
  product-line questions stay open beyond this increment. One is whether a
  future scope decision under ADR 0014 takes the timed zonal vehicle network
  as common content of every member. That includes how it sits beside
  Vehicle-Target AEBS, the independence of the protected emergency command
  path and the HMI display. Those existing scope decisions come from ADR 0014,
  ADR 0023 and ADR 0026. What that means
  for `gapEESafetyPathArchitecture` and `gapEEBrakeHandoff` also stays open,
  along with whether later E/E topologies or timing tiers enter as deferred
  variability. This increment admits nothing.

The one blocking check of Phase 3 evaluates the characteristics recorded.
Because this phase records none, the Method Check reports Phase 3 as having
nothing to evaluate. Review judges the classification.

## Stakeholder needs (Phase 4)

The [stakeholder
needs](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml)
say what the parties of the Phase 1 concerns expect of the timed zonal vehicle
network. Each need is held by the parties it serves and leads its source with
the concern it comes from. Each has one planned stakeholder review on the
Phase 2 scenarios it covers, carried out by the roles that check the answer.

- `NEED-EE-004`: the timed vehicle network carries each driving command of the
  central computer to the actuation ECU on each route. It keeps end-to-end
  delay and variation bounded while competing background traffic shares the
  network. Vehicle occupants and road users. Reviewed by `SC-EE-013` on
  `SC-EE-008`, `SC-EE-009` and `SC-EE-010`.
- `NEED-EE-005`: the timed vehicle network applies each valid driving command
  to the vehicle on each route. That holds under bounded node clock offset and
  drift while competing background traffic shares the network. Vehicle
  occupants and road users. Reviewed by `SC-EE-014` on `SC-EE-011`.
- `NEED-EE-006`: on each route, the timed vehicle network applies to the
  vehicle no driving command made invalid or older than its age bound. That
  covers commands affected by a fault of the network, competing background
  traffic or node clock offset beyond its bound. Vehicle occupants and road
  users. Reviewed by `SC-EE-015` on `SC-EE-010`, `SC-EE-011` and `SC-EE-012`.
  That review also asks whether the stop response followed when no valid
  command reached actuation within its bound, and when.
- `NEED-EE-007`: each run identifies the route that carried the driving
  command. It also identifies the topology, traffic-shaping configuration,
  clock configuration and revision of the timed vehicle network that ran.
  Verification engineers and product-line engineers, who use the run identity
  in their own work. Reviewed by `SC-EE-016` on all five scenarios
  (`SC-EE-008` to `SC-EE-012`).

Five concerns get no need of their own. Three cover competing background flows
across the boundary, the internal traffic-shaping path, and the extended zonal
topology. The fourth covers node clock-synchronization allocation across the
four compute nodes. The fifth covers the temporal sequence from command issue
through transit under competing load and clock offset to actuation and stop
response. Their roles check the answer rather than use it, as in the
stakeholder needs of INC-DRIVING-002, INC-EE-001 and INC-HMI-001. Each concern
is therefore a question for a planned review. `NEED-EE-004` names the first
three in its source, and `SC-EE-013` asks them. `NEED-EE-005` names
clock-synchronization allocation, and `SC-EE-014` asks it. `NEED-EE-006` names
the temporal sequence, and `SC-EE-015` asks it. No need states a number or
selects a shaping or synchronization mechanism. Phase 5 derives the
requirements along with concrete end-to-end delay, variation, age and
clock-offset limits with explicit time-domain bindings. Phase 5 also derives
command-detection, invalid-command rejection and stop-response behavior
preserving INC-EE-001 (`REQ-EE-007` to `REQ-EE-009`, after `REQ-MW-006`,
`REQ-DRIVING-028` and `REQ-DRIVING-039`). Phases 6 to 8 decide the mechanisms.

`tests/test_ee_network_timing_needs_requirements.py` pins the needs, their
holders and sources, and the planned reviews with their scenarios. It also
pins the two table views and the wording a need may not use. The Phase 4 gates
check that each need has a statement, a stakeholder, a source, a rationale and
a planned review. Review judges whether the needs are the right ones.

## Requirements (Phase 5)

The [requirements](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml)
state what the timed zonal vehicle network shall do and how each obligation is
verified. Each has one subject, the timed vehicle network, and derives from
one Phase 4 need via `DerivesFromNeed`. Each carries one verification method
and explicit success criteria. They derive from `NEED-EE-004` to `NEED-EE-007`
and preserve `INC-EE-001` command-path properties (`REQ-EE-001` to
`REQ-EE-010`, after `REQ-MW-006`, `REQ-DRIVING-028` and `REQ-DRIVING-039`).
They stay within the framing scope cap of at most thirteen requirements. An
owner decision of 2026-12-01 raised that proposal cap from ten so every
obligation stays singular with clean Rule 5 isolation and separate verdicts.
Every measured wall-clock delay, spread and clock-offset limit holds for the
software testbed on its host kernel only. Those limits make no hardware timing,
safety, freedom-from-interference, compliance or product-line admission claim.

- `REQ-EE-011`: one four-node zonal topology holding the zone-controller route
  and the direct route. It includes Ethernet traffic-shaping elements on the
  Ethernet backbone and compute-node egress interfaces. It also includes node
  clock-synchronization elements on each of the four compute nodes. From
  `NEED-EE-004`, by inspection; a design constraint.
- `REQ-EE-012`: driving commands taken only from the Eclipse S-CORE path. From
  `NEED-EE-004`, by test; a design constraint.
- `REQ-EE-013`: driving commands confined to the elements of the active route
  and competing background traffic confined to the background path. From
  `NEED-EE-004`, by test; a design constraint.
- `REQ-EE-014`: each driving command unaffected by a fault carried once, in
  order and unchanged from the command boundary interface to the actuation ECU.
  Applies in shaped or direct-route runs, including `SC-EE-012`. From
  `NEED-EE-004`, by test; functional.
- `REQ-EE-015`: at least 80% of offered competing background traffic bytes
  carried from the competing-load boundary interface across the background path
  to the non-actuation boundary interface. Applies in every run without
  Ethernet backbone link loss. From `NEED-EE-004`, by test; functional.
- `REQ-EE-016`: carriage delay of each unaffected driving command, including
  actuation check, within 20 ms of wall-clock time. Applies in runs without a
  300 ms delay fault when traffic shaping is active or on the direct route.
  From `NEED-EE-004`, by test; a performance requirement.
- `REQ-EE-017`: nearest-rank 99th-percentile minus 50th-percentile carriage
  delay within 5 ms of wall-clock time over at least 200 commands. Applies in
  fault-free runs when traffic shaping is active or on the direct route. From
  `NEED-EE-004`, by test; a performance requirement.
- `REQ-EE-018`: node clock offset between each other compute node and the
  central computer network node within 5 ms in magnitude of wall-clock time.
  Applies in shaped or direct-route runs without link loss, a 300 ms delay
  fault or clock-offset injection. From `NEED-EE-005`, by test; a performance
  requirement.
- `REQ-EE-019`: each valid driving command applied at the actuation ECU upon
  arrival check without queued delay. Uses local-clock validity
  [-5 ms, +100 ms] of simulation time. Applies until more than 200 ms of
  simulation time pass without a valid driving command or the stop response
  starts. From `NEED-EE-005`, by test; functional.
- `REQ-EE-020`: each element passes on the issue time, sequence count and check
  value of every driving command as received without computing any anew. From
  `NEED-EE-006`, by analysis; a design constraint.
- `REQ-EE-021`: until the stop response starts, the actuation ECU gives the
  vehicle only the last valid driving command it applied. That output holds
  its steering angle and acceleration. From `NEED-EE-006`, by test; functional.
- `REQ-EE-022`: stop response onset at the actuation ECU later than 200 ms and
  at most 300 ms of simulation time. Measured from last valid arrival or run
  start once more than 200 ms pass with no valid driving command reaching
  actuation. From `NEED-EE-006`, by test; functional.
- `REQ-EE-023`: timed network identity recorded before taking the first driving
  command of each run, separating source-reproducible file digests from
  verbatim runtime settings. This enables judged run-set build parity across
  paired `SC-EE-008` and `SC-EE-010` runs. From `NEED-EE-007`, by test;
  functional.

Eight Phase 5 decisions fix the scope cap, timing budgets, validity margins and
testbed obligations recorded in the requirements and gap comments:

- **Scope-cap expansion (2026-12-01):** raising the proposal cap from ten to
  thirteen requirements keeps every obligation singular. It restores functional
  command carriage (`REQ-EE-014`) across `SC-EE-012` and non-starved competing
  background traffic carriage (`REQ-EE-015`, at least 80% of offered bytes). It
  keeps `REQ-EE-012` as the sole Eclipse S-CORE ingress constraint under Rule 5
  while `REQ-EE-013` path isolation remains source-neutral.
- **Time-domain binding and clock epoch:** carriage delay (`REQ-EE-016`), delay
  spread (`REQ-EE-017`) and node clock offset (`REQ-EE-018`) count in host
  wall-clock time. Carriage delay covers receipt, check and output commit.
  Command issue time, age validity (`REQ-EE-019`, `REQ-EE-021`) and
  stop-response onset (`REQ-EE-022`) count in simulation time. System 2
  advances simulation time at 1:1 with wall-clock time. It anchors the central
  computer network node's local node clock to simulation time in every judged
  run.
- **Carriage delay, spread estimator and stream length:** `REQ-EE-016` tightens
  the unloaded 50 ms share of `INC-EE-001` `REQ-EE-005` to a 20 ms wall-clock
  ceiling. That ceiling also covers unaffected commands in `SC-EE-012` loss,
  repetition, corruption and link-loss runs. `REQ-EE-017` sets a 5 ms
  wall-clock nearest-rank 99th-minus-50th-percentile spread over at least 200
  driving commands (`>= 20 s` at 10 Hz). That budget leaves 30 ms of headroom
  below the 100 ms age bound and discounts up to two isolated non-PREEMPT_RT
  host outliers. It fails on any unarrived command and pairs against unshaped
  `SC-EE-010`.
- **Distributed node clock-offset budget, drift and validity window:**
  `REQ-EE-018` holds absolute node clock offset within 5 ms in magnitude of
  wall-clock time throughout the run. That bound limits cumulative node clock
  drift. It keeps worst-case observed age at 75 ms (`<= 100 ms`) and prevents
  negative offsets up to `-5 ms` from causing false command exclusion. It also
  keeps maximum consecutive command spacing at 170 ms of wall-clock time
  (180 ms across a 10 ms offset swing, `< 200 ms` stop-response onset).
- **Beyond-tolerance clock offsets and fault margins:** `SC-EE-011` holds
  `+150 ms` and `-150 ms` clock offsets for the remainder of the run. Those
  offsets stay clear of `[-5 ms, +100 ms]` even at maximum 70 ms transit delay.
  They stay at least 50 ms past `+100 ms` and 75 ms below `-5 ms`. `REQ-EE-016`
  guarantees at least 230 ms across a single loss or corruption in `SC-EE-012`,
  and `SC-EE-012` holds delayed commands for 300 ms. Faults, clock offsets and
  sustained `SC-EE-010` bursts act at least 500 ms before run end, with each
  run ending 100 ms after the last command. That spacing ensures deterministic
  stop-response onset later than 200 ms and at most 300 ms on every clock.
- **Monotonic elapsed-absence timer:** the actuation ECU counts the `> 200 ms`
  stop-response absence window on elapsed local time independent of
  synchronized clock-offset steps. A clock-offset step therefore causes the
  stop response only after more than 200 ms pass without a valid driving
  command.
- **Preserved `INC-EE-001` detection, soundness and stop response:**
  `REQ-EE-020` preserves detection-part pass-through by analysis across
  `SC-EE-010` to `SC-EE-012`. `REQ-EE-021` preserves output soundness (only
  last valid command applied). `REQ-EE-022` preserves the 4 m/s² deceleration
  and held-steering (or 0°) stop response after `REQ-DRIVING-020` to
  `REQ-DRIVING-022` and `REQ-DRIVING-028`.
- **Reviewer-question concerns and Rule 5 variability:** all five Phase 1
  reviewer-question concerns map into Phase 5 requirements (`REQ-EE-011` to
  `REQ-EE-022`). Only `REQ-EE-012` names the Eclipse S-CORE path, so Phase 9
  links only `REQ-EE-012` to `eclipseSCORE`. The other twelve requirements stay
  source-neutral and carry no feature link of their own.

A comment about `gapEETimingBudgetsNotSet` records what Phase 5 fixes and what
stays open for Phases 6 to 8 and the host readiness probe. A comment about
`gapEETimingHostJitterAndPreemptRt` and `gapEETimingTestbedOrchestrationOpen`
records what the criteria ask of System 2.
`tests/test_ee_network_timing_requirements.py` pins the requirements,
derivations, terms, gap comments and table view. The Phase 5 gates check that
each requirement has a statement, one subject, a `DerivesFromNeed` link and one
verification method. Review judges whether the requirements are the right ones.

## Functional architecture (Phase 6)

Phase 6 breaks the timed zonal vehicle network into seven functions in
[DE4SDV_EENetworkTimingFunctionalArchitecture](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_functional_architecture.sysml).
Those functions are `recordTimedNetworkIdentity`, `synchronizeNodeClocks`,
`takeTimedDrivingCommand`, `carryTimedDrivingCommand`,
`carryCompetingBackgroundTraffic`, `checkTimedDrivingCommand` and
`applyTimedDrivingCommand`. Eleven of the thirteen Phase 5 requirements
allocate to them across seventeen allocations. `recordTimedNetworkIdentity`
carries `REQ-EE-023`, `synchronizeNodeClocks` carries `REQ-EE-018`,
`takeTimedDrivingCommand` carries `REQ-EE-012`, and
`carryCompetingBackgroundTraffic` carries `REQ-EE-015`.
`carryTimedDrivingCommand` carries `REQ-EE-014` and `REQ-EE-020`, and shares
`REQ-EE-016` and `REQ-EE-017` with `checkTimedDrivingCommand` and
`applyTimedDrivingCommand`. `checkTimedDrivingCommand` and
`applyTimedDrivingCommand` also share `REQ-EE-019` and `REQ-EE-021`, while
`applyTimedDrivingCommand` alone carries `REQ-EE-022`. Two structural
constraints stay unallocated in Phase 6: `REQ-EE-011` (topology) and
`REQ-EE-013` (active-route and background-path confinement).

The functions stay route-independent and technology-independent.
`carryCompetingBackgroundTraffic` has no flow into command checking or
actuation output, keeping background carriage structurally separate from
actuation. `synchronizeNodeClocks` feeds local node clock readings only to
`checkTimedDrivingCommand` for `[-5 ms, +100 ms]` age checking.
`applyTimedDrivingCommand` tracks absence on monotonic elapsed local time so
synchronized clock-offset steps never trigger a false stop response. The stop
response is a state of `applyTimedDrivingCommand` leaving on the same output as
applied commands, not a second command source. Before taking the first command,
`recordTimedNetworkIdentity` collects startup identity reports from command
carriage, background carriage, clock synchronization and command checking.

`EETimedVehicleNetworkSystemProcess` runs the timed vehicle network between all
six Phase 2 context parts, bound by reference. Its documentation states the
competing-load, clock-offset and fault sequence, answering
`eeCompetingLoadExchangeConcern` and `eeTimingClockBehaviorConcern`.
`EETimedActuationStates` defines the three actuation ECU states and three
transitions, with none leaving `timedGivingStopResponse`.
`EETimedVehicleNetworkFunctionalBoundary` defines two input ports and two
output ports using ISQ quantities and natural byte counts, with zero vehicle
signal specification typing.

Five views publish Phase 6: the function breakdown tree, the
requirement-to-function matrix, the system process, the state table and the
functional interface tree. Phase 7 owns allocating functions to logical
elements and defining logical active-route and background-path exchanges
(`REQ-EE-011`, `REQ-EE-013`). Phase 8 owns concrete traffic-shaping disciplines
(`gapEETimingShapingMechanismOpen`), clock-synchronization mechanisms
(`gapEETimingClockSyncModelOpen`), configuration files, signal typing,
`REQ-EE-020` analysis and dependencies carrying `REQ-EE-011` and `REQ-EE-013`.
The readiness probe and Phase 10 own testbed orchestration, host-jitter
separability and measured verdicts.
`tests/test_ee_network_timing_functional_architecture.py` pins the Phase 6
functions, flows, isolation, states, boundary, views and guide.

## Logical architecture (Phase 7)

Phase 7 gives the timed vehicle network five logical elements in
DE4SDV_EENetworkTimingLogicalArchitecture. EETimedVehicleNetworkLogicalSystem
specializes EETimedVehicleNetworkFunctionalBoundary under the
LogicalArchitecture anchor, so it keeps the four boundary ports. Native
untyped allocations assign each of the seven Phase 6 functions to its carrying
logical element. On 2026-12-05 the owner chose five logical elements for seven
functions. Functions share a logical element when nothing asks for separate
placement. They split where a requirement constrains an exchange, confines a
path, or demands survival when another part fails.

- eeTimedIdentityRecorder carries recordTimedNetworkIdentity (REQ-EE-023). The
  record covers build and configuration identity across all four other logical
  elements before the first driving command, so it stands alone. It takes one
  startup identity report from each of the four other logical elements.
- eeTimedClockSynchronizer carries synchronizeNodeClocks (REQ-EE-018). It
  spans all four nodes under REQ-EE-011 and provides local clock readings to
  the actuation end, including under SC-EE-011 clock-offset injection, so it
  stands alone.
- eeTimedCommandCarrier carries takeTimedDrivingCommand and
  carryTimedDrivingCommand (REQ-EE-012, REQ-EE-014, REQ-EE-016, REQ-EE-017 and
  REQ-EE-020). Nothing asks instantaneous intake and carriage to sit apart.
- eeTimedBackgroundCarrier carries carryCompetingBackgroundTraffic
  (REQ-EE-015). REQ-EE-013 confines competing background traffic to the
  background path. Zero connections link this element to command carriage,
  clock synchronization or actuation, so it stands alone.
- eeTimedActuationEnd carries checkTimedDrivingCommand and
  applyTimedDrivingCommand (REQ-EE-016, REQ-EE-017, REQ-EE-019, REQ-EE-021 and
  REQ-EE-022). Checking and application share four requirements at the end of
  the active route. It stands apart from command carriage and clock
  synchronization because it keeps working when either fails. On monotonic
  local time, it starts the stop response once more than 200 ms of simulation
  time pass without a valid command.

Four boundary delegations link the inherited ports to the elements that take
or provide their items. They keep one driving-command input (REQ-EE-012) and
isolate competing background traffic from actuation. Carried driving commands
run from the timed command carrier to the timed actuation end. Local clock
readings run from the node clock synchronizer to the timed actuation end. Four
startup identity reports run to the timed identity recorder before the first
driving command. REQ-EE-011 and REQ-EE-013 constrain the topology, routes,
traffic-shaping placement and path confinement. Phase 8 carries both
requirements by the elements that it places on the routes. No standalone
traffic-shaper logical element exists because Phase 6 declares no separate
shaping function; Phase 8 selects the traffic-shaping discipline and
clock-synchronization mechanism.

Three views publish Phase 7: the logical structure tree, the
function-to-logical-element mapping matrix and the internal exchange
interconnection diagram.
`tests/test_ee_network_timing_logical_architecture.py` pins the five elements,
ten connections, path isolation, seven allocations, three views, package
skeleton and guide parity.

## E/E realization (Phase 8)

Both Phase 8 sections describe the executed revision, not the current model.
The first package is the
[E/E realization](https://github.com/de4sdv/DE4SDV/blob/eb23f669672b1368b3714834c5b963a593ba7075/textual-notation-of-model/packages/features/ee/ee_network_timing_physical_ee_realization.sysml),
`DE4SDV_EENetworkTimingPhysicalEERealization`: four active compute nodes, four
links, wire items, priority shaping and node clock synchronization. The second
package, `DE4SDV_EENetworkTimingPhysicalSoftwareRealization`, places node
software, execution layers, local hardware abstraction boundaries and
`SoftwareToNodeAssignment` allocations. On 2026-12-05 the owner chose this
two-package split and `IEEE 802.1Q` strict-priority queuing with VLAN Priority
Code Point (PCP) classes. The owner also chose `IEEE 802.1AS` plus `CanTSyn`
clock synchronization.

- **Central computer (`EETimedCentralComputer`, `eeTimedNetworkSide`):**
  carries `eeTimedIdentityRecorder`, `eeTimedCommandCarrier`,
  `eeTimedBackgroundCarrier` and `eeTimedClockSynchronizer`. Its network side
  takes driving commands solely from the Eclipse S-CORE `mw::com` path
  (`REQ-EE-012`) and packs each into one 24-byte CAN FD frame unchanged
  (`REQ-EE-020`). It tags driving-command `IEEE 1722` packets and
  `IEEE 802.1AS` clock-sync packets in the high-priority VLAN PCP class. It
  tags competing background Ethernet frames in the lower-priority class
  (`REQ-EE-013`, `REQ-EE-015`). It acts as Ethernet Grandmaster and direct
  CAN FD Time Master (`REQ-EE-018`) and records timed network identity before
  the first command (`REQ-EE-023`).
- **Actuation zone controller (`EETimedActuationZoneController`):** carries
  `eeTimedCommandCarrier` and `eeTimedClockSynchronizer`. It unpacks each
  `IEEE 1722` command packet onto its zone CAN FD bus and repacks nothing
  (`REQ-EE-014`, `REQ-EE-020`). It receives zero competing background Ethernet
  frames (`REQ-EE-013`). It follows `IEEE 802.1AS` from the Ethernet backbone
  and acts as zone CAN FD `CanTSyn` Time Master (`REQ-EE-018`). Before the
  first command, it sends high-priority VLAN PCP startup identity packets onto
  the backbone (`REQ-EE-023`). Those packets carry its own identity and, on the
  zone route, the actuation ECU identity.
- **Other zone controller (`EETimedOtherZoneController`):** carries
  `eeTimedBackgroundCarrier` and `eeTimedClockSynchronizer`. It takes
  lower-priority competing background Ethernet frames off the Ethernet backbone
  and hands them to the non-actuation destination (`REQ-EE-013`, `REQ-EE-015`).
  It receives zero driving commands and follows `IEEE 802.1AS` (`REQ-EE-018`).
  Before the first command, it sends its high-priority VLAN PCP startup
  identity packet onto the Ethernet backbone (`REQ-EE-023`).
- **Actuation ECU (`EETimedActuationECU`):** carries `eeTimedActuationEnd` and
  `eeTimedClockSynchronizer`. It takes identical `EETimedCommandFrame` bytes on
  both routes (`REQ-EE-014`, `REQ-EE-020`) and follows `CanTSyn` on the active
  CAN FD link (`REQ-EE-018`). It checks command age across `[-5 ms, +100 ms]`
  against its local node clock and applies valid commands immediately. It
  tracks `> 200 ms` absence on monotonic elapsed local time (`REQ-EE-019` to
  `REQ-EE-022`). Before the first command, it sends its startup identity frame
  on the active route (`REQ-EE-023`).
- **Links and context sinks:** `EETimedEthernetBackbone` enforces strict
  `IEEE 802.1Q` priority queuing and isolates command packets from background
  frames (`REQ-EE-013`, `REQ-EE-015` to `REQ-EE-017`). `EETimedActuationZoneCANFDBus`
  and `EETimedDirectCANFDLink` carry command, `CanTSyn` and startup identity
  frames unchanged. `EETimedOtherZoneCANFDBus` carries zero items. Every link
  computes nothing. Two external System 1 sinks (`EETimedActuatedVehicle` and
  `EETimedNonActuationDestinationContext`) receive outputs and send nothing
  back.

`EETimedCommandFrame` reuses the two `DE4SDV_VSS_Extensions` driving-command
signals beside the inherited Phase 6 quantities and adds no new VSS extension.
Detection parts, background frames, clock-sync frames and startup identity
frames are protocol or configuration metadata, no vehicle signals. Ten untyped
allocations map all five Phase 7 logical elements across the four active
compute-node elements. Twenty-one signal mappings cover every logical-to-node
crossing, and three dependencies carry `REQ-EE-011`, `REQ-EE-013` and
`asmEETimingBuildsOnINC001Baseline`. `IEEE 802.1Qbv` (`ALT-EE-TIMING-QBV-001`)
remains a later hardware-TSN candidate. The host readiness probe of 2026-12-05
shows software time-aware queuing stalls under rate-limited child queues on the
target Linux testbed kernel. Two Phase 8 E/E gaps stay open:
configuration files named by role (`gapEETimedConfigurationNamedByRole`) and
node software realization (`gapEETimedNodeSoftwareOpen`).

Three views frame all three Phase 1 Physical concerns directly. They publish
the physical structure tree (`eeNetworkTimingPhysicalStructureView`), the
five-by-four logical-to-physical mapping matrix
(`eeNetworkTimingPhysicalLogicalMappingView`), and the exchange diagram
(`eeNetworkTimingTrafficShapingExchangeView`).
The [E/E test at that revision](https://github.com/de4sdv/DE4SDV/blob/eb23f669672b1368b3714834c5b963a593ba7075/tests/test_ee_network_timing_physical_ee_realization.py) pins the four compute
nodes, four links, wire items and 25 connections. It also checks path isolation,
ten allocations, 21 signal mappings, three views and this section.

## Software realization (Phase 8)

The second package at the executed revision is the
[software realization](https://github.com/de4sdv/DE4SDV/blob/eb23f669672b1368b3714834c5b963a593ba7075/textual-notation-of-model/packages/features/ee/ee_network_timing_physical_software_realization.sysml),
`DE4SDV_EENetworkTimingPhysicalSoftwareRealization`. It imports all four
active compute nodes from `DE4SDV_EENetworkTimingPhysicalEERealization` and
never redeclares them. Ten single-responsibility software elements realize the
five Phase 7 logical elements across four node software stacks. Ten typed
`SoftwareToNodeAssignment` allocations place those elements onto all four
imported compute nodes. Those allocations record structural placement only,
with no deployment, scheduling or runtime claim. Five local node-level HALs
keep `DE4SDV_SDVPlatformStack` untouched (`ALT-EE-TIMED-SW-STACKHAL-001`).

- **Central computer software stack (`EETimedCentralSoftwareStack`):** runs on
  main-side `OSPlatformLayer` and `EclipseSCORE` above
  `EETimedCentralNetworkHAL`, leaving the guest and hypervisor side separate.
  Four services assign to `eeTimedCentralComputer`.
  `EETimedNetworkIdentityRecorderService` collects startup identity from all
  three remote nodes, writes the identity file and releases
  `EETimedSwIdentityReady` (`REQ-EE-023`). `EETimedNetworkGatewayService`
  takes each Eclipse S-CORE `mw::com` command (`REQ-EE-012`) with no vehicle
  signal broker (`ALT-EE-VSSBROKER-001`). It builds the 24-byte CAN FD frame
  unchanged (`REQ-EE-020`) and sends high-priority `IEEE 802.1Q` VLAN PCP
  `IEEE 1722` `ACF_CAN` packets or direct frames.
  `EETimedBackgroundTrafficService` tags competing background Ethernet frames
  in the lower-priority best-effort class (`REQ-EE-013`, `REQ-EE-015`).
  `EETimedCentralClockSyncService` runs `IEEE 802.1AS` Ethernet Grandmaster,
  direct CAN FD `CanTSyn` Time Master and local synchronized clock supply
  (`REQ-EE-018`).
- **Actuation zone controller software stack
  (`EETimedActuationZoneSoftwareStack`):** runs on MCU-class
  `EETimedEmbeddedRuntimeLayer` above `EETimedActuationZoneNetworkHAL`. Two
  firmware elements assign to `eeTimedActuationZoneController`.
  `EETimedActuationZoneGatewayFirmware` unpacks high-priority command packets
  onto the zone CAN FD bus unchanged (`REQ-EE-014`, `REQ-EE-020`) and emits
  pre-run startup identity packets (`REQ-EE-023`).
  `EETimedActuationZoneClockSyncFirmware` follows `IEEE 802.1AS` from the
  backbone and acts as zone CAN FD `CanTSyn` Time Master (`REQ-EE-018`).
- **Other zone controller software stack (`EETimedOtherZoneSoftwareStack`):**
  runs on `EETimedEmbeddedRuntimeLayer` above `EETimedOtherZoneNetworkHAL`.
  Two firmware elements assign to `eeTimedOtherZoneController`.
  `EETimedOtherZoneBackgroundFirmware` hands lower-priority background
  Ethernet frames to the non-actuation sink (`REQ-EE-013`, `REQ-EE-015`) and
  emits its pre-run startup identity packet (`REQ-EE-023`).
  `EETimedOtherZoneClockSyncFirmware` follows `IEEE 802.1AS` from the Ethernet
  backbone (`REQ-EE-018`). Zero driving-command or CAN FD port exists here.
- **Actuation ECU software stack (`EETimedActuationSoftwareStack`):** runs on
  `EETimedEmbeddedRuntimeLayer` above `EETimedActuationNetworkHAL` and
  `EETimedActuationOutputHAL`. Two firmware elements assign to
  `eeTimedActuationECU`. `EETimedActuationControlFirmware` checks the 32-bit
  CRC, sequence count and `[-5 ms, +100 ms]` issue-time age against
  synchronized node time (`REQ-EE-019` to `REQ-EE-021`). It tracks `> 200 ms`
  absence on monotonic elapsed local time independent of clock-offset steps.
  It latches the 4 m/s² stop response (held steering angle or 0°) by 300 ms
  (`REQ-EE-022`). It hands `EETimedSwActuatorMotionSetpoint` (typed by
  `DE4SDV_VSS_Extensions` with no new VSS extension) to smart low-level
  actuators with no vehicle speed input (`ALT-EE-TIMED-SW-SPEEDLOOP-001`). It
  also sends startup identity on the active route (`REQ-EE-023`).
  `EETimedActuationClockSyncFirmware` follows `CanTSyn` on the active CAN FD
  link and supplies synchronized node time (`REQ-EE-018`).

Twelve signal mappings cover every software element and software-contract
crossing. Two Phase 8 software gaps stay open: concrete OS, RTOS and hardware
board selection (`gapEETimedSwRuntimeNotSelected`) and Phase 10 runnable
implementation (`gapEETimedSwImplementationOpen`). Three views publish this
package: `eeNetworkTimingSoftwareStructureView`,
`eeNetworkTimingSoftwareLogicalMappingView` and
`eeNetworkTimingSoftwareExchangeView`.
The [software test at that revision](https://github.com/de4sdv/DE4SDV/blob/eb23f669672b1368b3714834c5b963a593ba7075/tests/test_ee_network_timing_physical_software_realization.py) pins the ten
software elements, five HALs, 43 connections, 26 binds and path isolation. It
also pins ten allocations, ten `SoftwareToNodeAssignment` placements, twelve
signal mappings, three views and this section.

## Variability and configuration (Phase 9)

Phase 9 defines the configured product `EE-CONFIG-002` in the
[variability and configuration slice](../../configuration-management/baselines/bl-ee-002-p11.md),
`DE4SDV_EENetworkTimingVariabilityConfiguration`. Phase 3 records no
feature-model delta for the timed zonal vehicle network. `EE-CONFIG-002`
therefore reuses the existing VisionPilot S-CORE reference configuration
(`driverAssistanceVisionPilotSCOREReference`) without changing any feature,
constraint, shared asset, configuration, receipt or projection.

`EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct` specializes
`ProductLineConfiguredProduct` and no member-product type. It composes three
parts: `DriverAssistanceVisionPilotSCOREReference`, the Phase 8 E/E topology
and the Phase 8 software realization. Two bindings link the central computer's
referenced `eeTimedSwCentralOS` and `eeTimedSwCentralSCORE` layers to Linux
(`osPlatform`) and Eclipse S-CORE (`middleware`). All three microcontroller
embedded runtime layers (`eeTimedSwActZoneRuntime`,
`eeTimedSwOtherZoneRuntime` and `eeTimedSwActRuntime`) remain unbound because
`SDVPlatformStack` models one central SoC (`gapEETimedSwRuntimeNotSelected`).

`EE-CONFIG-002` binds the exact committed `sdv_product_line.receipt.json`
SHA-256 shared with `DRIVING-CONFIG-002`, `HMI-CONFIG-001` and
`EE-CONFIG-001`. It traces both Phase 8 realizations and inherits three
product-side Phase 8 gaps: `gapEETimedConfigurationNamedByRole`,
`gapEETimedSwRuntimeNotSelected` and `gapEETimedSwImplementationOpen`. System
2 verification-environment gaps (`gapEETimingTestbedOrchestrationOpen` and
`gapEETimingHostJitterAndPreemptRt`) stay outside System 1. Under Rule 5
(dependency form), `eeTimedVehicleNetworkSystem` carries no feature link. Only
`REQ-EE-012` declares `reqTakeCommandsOnlyFromSCOREPathOnEclipseSCORE` to
`eclipseSCORE` in `DE4SDV_EENetworkTimingNeedsRequirements`.

Two tree views publish Phase 9: `eeTimedProductLineConfigurationView` and
`eeTimedProductModelAssemblyView`. This slice is configuration evidence only
and proves no runtime behavior, timing budget or requirement satisfaction.
`tests/test_ee_network_timing_variability_configuration.py` pins the reused
projection, receipt SHA-256, bindings, gap inheritance, Rule 5 link, two
views, naming registration and this section.

## Verification and evidence (Phase 10, slices 10a and 10b)

Phase 10 defines thirteen verification cases, the System 2 timed bench model
and twenty-six retained evidence records in
[verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/ee_verification.sysml),
`DE4SDV_EENetworkTimingVerificationEvidence`. That package also holds the
assurance structure. Thirteen cases (`VC-EE-011` to `VC-EE-023`) verify
`REQ-EE-011` to `REQ-EE-023` one-to-one without adding extra criteria. Each
binds its subject to the timed vehicle network realization inside
`EE-CONFIG-002`.

- **Methods and coverage:** `VC-EE-011` inspects the Phase 8 realizations and
  run-set configuration files (`REQ-EE-011`, `EVID-EE-044`). `VC-EE-020`
  analyzes the Phase 8 realizations, transit code and retained `SC-EE-010` to
  `SC-EE-012` records (`REQ-EE-020`, `EVID-EE-045`). The other eleven cases
  (`VC-EE-012` to `VC-EE-019` and `VC-EE-021` to `VC-EE-023`) test all 24
  judged paired runs across `SC-EE-008` to `SC-EE-012` (`EVID-EE-020` to
  `EVID-EE-043`). They cover both routes (`zoneControllerRoute` and
  `directLinkRoute`).
- **Verdict discipline and retained records:** Each case maps six outcomes
  onto native `VerdictKind` (`pass`, `fail`, `inconclusive`, `error`). Two
  schemas define the retained records:
  `RetainedEETimedVehicleNetworkRunEvidence` and
  `RetainedEETimedVehicleNetworkRealizationInspection`. Campaign
  `ee-timed-c2-20261206` at merged commit `eb23f669` ran all 24
  judged runs (`125/125` daemon exits `0`, `443/443` raw archive `SHA256SUMS`
  verified) under independent V&V audit. All thirteen cases yield
  `passBoundedVerification` (`pass`), and `REQ-EE-011` to `REQ-EE-023` carry
  process status `VVStatus::Completed`.
- **Key measured bounds:** Across all 20 non-delay shaped or direct runs
  (`3,508` unaffected commands), worst-case wall-clock carriage delay was
  `2.004 ms` (`<= 20.0 ms`). Paired `SC-EE-008` shaped (`0.548 ms` spread,
  `1.458 ms` max) beat `SC-EE-010` unshaped (`50.429 ms` spread, `51.456 ms`
  max) by 92x at `100.0%` background carriage. All 8 fault-free runs held
  `0.333` to `0.696 ms` spread (`<= 5.0 ms`). All 13 synchronized runs held
  per-run max remote clock offset of `0.867` to `1.667 ms` (`<= 5.0 ms`). All
  16 stop runs latched `-4.00 m/s^2` in `200.019` to `200.568 ms`, with zero
  misfires on all 8 non-stop runs.
- **System 2 deployment and residual limits:** `eeTimedBenchRuntimeTopology`
  projects six ephemeral runtime artifacts on demand with zero committed
  configuration YAML or JSON copies. `vxedge 0.35.1 manifest validate` exited
  0 while live runs used isolated Linux `ip netns` namespaces on
  non-PREEMPT_RT kernel `7.0.0-1017-gcp`. Residual limits stay recorded in
  `gapEETimingVerificationEnvironmentOpen` for Phase 11 disposition, and need
  validation stays planned in Phase 4 (`SC-EE-013` to `SC-EE-016`).
- **Committed evidence bundle:** Small machine-readable records sit in
  [`implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/`](../../implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/README.md)
  (`ee-timed-c2-20261206`).

Two views publish Phase 10: `eeNetworkTimingAssuranceView` (a tree framing
`eeTimingVerdictConcern` with all 26 retained evidence items) and
`eeNetworkTimingVerificationCasesView` (a seven-column table framing
`eeNetworkTimingVerificationCasesConcern`).
`tests/test_ee_network_timing_verification_evidence.py` and
`tests/test_ee_network_timing_c2_evidence.py` pin all thirteen cases, enums,
verdict map, schemas and 26 retained items. They also pin the bench topology,
assurance structure, both views, evidence bundle and this section.

## Baseline (Phase 11)

`ee_network_timing_framing.sysml` holds the baseline decision of the
increment, `eeNetworkTimingBaselineDecision` (BL-EE-002-P11). Each of the 11
gap records across the increment packages states the disposition the baseline
gives it. The framing view shows the baseline decision beside the framing
decision it answers.

- **Accepted: the increment model, bench and bounded timing evidence.** The
  baseline accepts the SysML model of phases 0 to 10 (`EE-CONFIG-002`), the
  pure-SysML-projected bench at merged commit `eb23f669`, and retained
  campaign `ee-timed-c2-20261206`. Campaign `ee-timed-c2-20261206` holds
  `EVID-EE-020` to `EVID-EE-045`, 24/24 runs, and 13/13 `pass` verdicts under
  unmodified evaluators and independent audit. By the owner decision of
  2026-12-06, the baseline advances the timed zonal vehicle network as a
  candidate toward reference admission. That candidate combines `IEEE 802.1Q`
  strict-priority shaping with `IEEE 802.1AS` and `CanTSyn` clock sync across
  both routes. It does not admit this topology as the reference vehicle
  network of the product line. Product-line admission waits for closed-loop
  driving, CAN sensor feedback, hardware-in-the-loop calibration, safety-path
  containment (`gapEESafetyPathArchitecture`) and ADR 0014 scope change
  control.
- **Known limits: accepted, open in this baseline.**
  `gapEETimingHostJitterAndPreemptRt`: non-PREEMPT_RT host scheduling jitter
  on cloud kernel `7.0.0-1017-gcp` remains an open software-testbed limit.
  Paired shaping control and percentile bounds separate host noise from
  queuing effects without proving hardware or PREEMPT_RT determinism.
- **Deferred to a later increment.** `gapEETimingReferenceAdmissionOpen`
  defers closed-loop driving, CAN sensor feedback, hardware-in-the-loop
  calibration, safety-path containment (gapEESafetyPathArchitecture) and
  ADR 0014 product-line scope admission. `gapEETimedSwRuntimeNotSelected`
  defers concrete System 1 OS, MCU RTOS and vehicle-target hardware board
  selection. `gapEETimingVerificationEnvironmentOpen` defers residual System 2
  bench limits: `vxedge vehicle up` containers, CLI-gated `SC-EE-011` offset
  injection and open-loop 200-command replay. It also defers planned Phase 4
  validation (`SC-EE-013` to `SC-EE-016`).
- **Withdrawn at the baseline decision.** Seven gaps have premises that no
  longer hold after phases 5 to 10; their records stay so earlier references
  keep their subject. Those gaps are `gapEETimingBudgetsNotSet`,
  `gapEETimingShapingMechanismOpen`, `gapEETimingClockSyncModelOpen`,
  `gapEETimingTestbedOrchestrationOpen`, `gapEETimedConfigurationNamedByRole`,
  `gapEETimedNodeSoftwareOpen` and `gapEETimedSwImplementationOpen`.

| Case | Verdict | Bounded evidence summary (`ee-timed-c2-20261206` at `eb23f669`) |
| --- | --- | --- |
| VC-EE-011 | pass | Inspection (`EVID-EE-044`) confirms one topology holding both routes, IEEE 802.1Q shaping, clock sync and zero committed YAML or JSON copies. |
| VC-EE-012 | pass | All 24 runs confirm every driving command enters the timed vehicle network solely from Eclipse S-CORE `mw::com`. |
| VC-EE-013 | pass | All 24 runs isolate driving commands to the active route and keep background frames off actuation interfaces. |
| VC-EE-014 | pass | All 23 shaped or direct runs carry every unaffected driving command once, in order and unchanged to actuation. |
| VC-EE-015 | pass | All 23 non-backbone-loss runs carry 100.0% of offered competing background bytes (limit >= 80.0%); backbone link-down carries 19.4%. |
| VC-EE-016 | pass | Across all 20 shaped or direct non-delay runs (3,508 commands), max unaffected carriage delay stays at 2.004 ms (limit <= 20.0 ms). |
| VC-EE-017 | pass | All 8 shaped or direct fault-free runs hold 0.333 to 0.696 ms spread (<= 5.0 ms). `SC-EE-008` beats `SC-EE-010` 92x (0.548 vs 50.429 ms). |
| VC-EE-018 | pass | All 13 synchronized shaped or direct runs (no delay or link-down) hold per-run max clock offset at 0.867 to 1.667 ms (<= 5.0 ms). |
| VC-EE-019 | pass | All 24 runs apply valid commands upon arrival check across `[-5.0, +100.0] ms` and drop commands outside tolerance. |
| VC-EE-020 | pass | Analysis (`EVID-EE-045`) and 4,239 traces confirm zero transit recomputation and verbatim bad-CRC pass-through at `eeTimedActuationZoneController`. |
| VC-EE-021 | pass | All 24 runs keep actuation output equal to the latest valid command until stop response; no invalid command applies. |
| VC-EE-022 | pass | All 16 stop runs latch `-4.00 m/s^2` in 200.019 to 200.568 ms; all 8 non-stop runs record zero misfires. |
| VC-EE-023 | pass | All 24 runs match 11/11 source digests, 6/6 projected runtime digests and 5/5 binary digests, verified on clean checkout. |

No hardware timing, PREEMPT_RT determinism, operational validation, safety,
freedom-from-interference, on-road, compliance, type-approval, certification,
homologation or product-line admission claim follows from this baseline. Every
verdict holds for the executed software-testbed configuration only.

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
  discipline governs the backbone is open for Phases 6 to 8. Candidate options
  include IEEE 802.1Qbv time-aware gating, IEEE 802.1Qav credit-based shaping
  or strict-priority queuing with VLAN priority classes. How competing
  background traffic classes are parameterized is also open for Phases 6 to 8.
- **Node clock-synchronization mechanism**
  (`gapEETimingClockSyncModelOpen`). System 1 node clock synchronization
  across the four compute nodes is open for Phases 6 to 8. Those phases decide
  whether it relies on IEEE 802.1AS / gPTP or bounded per-node clock-offset
  tolerance. How the Linux host testbed emulates or runs that synchronization
  belongs to the readiness probe and Phase 10 bench selection.
- **Testbed orchestration path** (`gapEETimingTestbedOrchestrationOpen`).
  System 2 bench orchestration is open until the host readiness probe and
  Phase 10 bench selection. One option runs through vxedge vehicle up, subject
  to vxedge all-container and TSN gateway readiness as documented in the
  folder upstream record. The other extends DE4SDV's Linux namespace harness
  with veth, tc queuing disciplines or OVS, linuxptp or container clock-offset
  controls, and vxcan.
- **Host scheduling jitter without PREEMPT_RT**
  (`gapEETimingHostJitterAndPreemptRt`). Standard cloud VM kernels without
  PREEMPT_RT and without hardware NIC timestamping add host scheduling noise
  that can obscure sub-millisecond shaping effects. Separating host-noise
  outliers from queuing-discipline latency is open for Phase 5 measurement
  criteria, the host readiness probe and Phase 10. This separation uses
  measurement criteria and System 2 testbed methods, such as paired unshaped
  control versus shaped treatment and kernel SO_TIMESTAMPING.
- **Reference vehicle-network admission boundary**
  (`gapEETimingReferenceAdmissionOpen`). Meeting software-testbed timing,
  shaping and clock-sync criteria in INC-EE-002 leaves several areas outside
  this increment. Those areas are closed-loop driving, CAN sensor feedback,
  hardware-in-the-loop calibration, safety-path containment
  (gapEESafetyPathArchitecture) and governed product-line scope admission (ADR
  0014). Reference vehicle-network admission stays open for the owner decision
  after INC-EE-002 and follow-up increments.

## Boundaries

The timed zonal vehicle network is a proposed **System 1** subject extending
the `INC-EE-001` topology down to the actuation ECU on CAN. It adds Ethernet
traffic shaping on the backbone and node egress interfaces, competing-load
separation, and node clock synchronization across the four compute nodes. That
scope makes no freedom-from-interference claim. Three parts of **System 1**
sit outside its boundary, and none is an enabler. They are the driving-command
source on the central computer and the Eclipse S-CORE path carrying the
command to the vehicle network. The third is the external vehicle-domain
applications generating background Ethernet traffic. The Linux software
testbed, its host, competing background traffic generators, timestamp probes
and clock-offset controls are **System 2** enablers, not vehicle features.
Command-stream replay, fault injection, records and evaluators are also
**System 2** enablers, not vehicle features. Testbed orchestration is chosen
after a readiness probe; this framing selects none.

Every measured latency and jitter figure belongs to the software testbed on
its host kernel. Those figures never belong to production automotive Ethernet
hardware, hardware PTP clocks or MCUs. No safety argument,
freedom-from-interference proof, compliance or product-line admission follows
from this framing.

## Next obligation and execution limits

The increment ended at its baseline decision. Use the Method Check of the
reviewed pull request to see the state of the model-content gates. It is not
proof that earlier engineering work is complete. Phase 3, the capability
classification, records no feature-model delta, and review judges it. Its one
blocking check has nothing to evaluate, so the Method Check lists Phase 3 as
vacuous, with a prompt for review.

The owner decided on 2026-11-30 to start `INC-EE-002` and frame it. Phases 1
to 10 progressed under owner decisions through 2026-12-06, with campaign
`ee-timed-c2-20261206` at commit `eb23f669` retaining `EVID-EE-020` to
`EVID-EE-045` (`REQ-EE-011` to `REQ-EE-023` at `VVStatus::Completed`). On
2026-12-06, the owner decided to close Phase 11 (`BL-EE-002-P11`) advancing
the timed zonal vehicle network as a candidate without reference admission.
Later increments take up what this baseline defers: closed-loop driving, CAN
sensor feedback, hardware-in-the-loop calibration and safety-path containment
(`gapEESafetyPathArchitecture`). Later increments also take up System 1
runtime selection, residual System 2 bench limits, stakeholder validation
(`SC-EE-013` to `SC-EE-016`) and ADR 0014 scope change control.

Before any paid cloud readiness probe or campaign, refresh the regional price,
capacity and available credit. Before that run, obtain the owner's
authorization and verify bounded shutdown with evidence export first. Starting
this increment launches no compute and authorizes no spend.

## Check the current model

Run `sysand sync`, `python scripts/check_repo.py` and `python
scripts/smoke_test.py`. Then run `python -m pytest
tests/test_shared_assets_vehicle_root.py
tests/test_shared_assets_ee_vehicle_network.py
tests/test_trace_allocation_completeness.py
tests/test_views_per_phase.py
tests/test_concern_docs_name_their_holders.py -q`. These are repository and
lexical checks, not SysML semantic validation and not runtime verification.
Use `python scripts/validate_sysml.py` where a licensed validator is
available, or request **Privileged Syside Validation** on the reviewed head.
Use the [bench checks](../../implementation/ee-network-timing-bench/README.md)
to test the projection and command supervisor. They do not repeat the campaign.

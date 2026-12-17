# E/E architecture increment

> **Historical baseline record (`BL-EE-001-P11`).** Living E/E vehicle-network
> engineering now consolidates `INC-EE-001` and `INC-EE-002` under
> `textual-notation-of-model/packages/shared-assets/ee-vehicle-network/` and
> `textual-notation-of-model/packages/shared-assets/verification/ee_verification.sysml`
> (ADR 0029, ADR 0030). The original `INC-EE-001` Phase 0 to 11 SysML model and
> projector stay preserved at tag `baseline/pre-mbple-consolidation-2026-12`
> (commit `1ff71fdc`) and commit `95d63671`.

The model of the product line describes one SoC as the compute of a member
product. The platform stack describes that SoC with a main side and an
optional guest side. The model names the vehicle network only as a boundary.
It does not say how a driving command leaves that computer and reaches an
actuator across a vehicle network. It also does not say what happens when that
network fails. This increment frames a first part of the electrical/electronic
(E/E) architecture of the product line: its vehicle network. That vehicle
network consists of one central computer, two zone controllers, an Ethernet
backbone and CAN at the edge. Across that network, it asks whether a driving
command's path keeps the properties that the model asks of command paths of
earlier increments. It judges two routes: through a zone controller, and over
a direct link.

**Status: baselined (Phase 11).** The baseline decision
(`eeArchitectureBaselineDecision`, `BL-EE-001-P11`, owner decision of
2026-11-30) accepts the increment deliverables as a retained candidate. Those
accepted deliverables are the Phase 0 to 10 model (`EE-CONFIG-001`), the
pure-SysML-projected bench at commit `95d63671`, and bounded virtual-vehicle
verification evidence from campaign `ee-s2-20261129`. Campaign
`ee-s2-20261129` produced 17/17 runs and 10/10 `pass` verdicts (`VC-EE-001` to
`VC-EE-010`). The decision does not admit this topology as the reference
vehicle network of the product line; see
[Baseline (Phase 11)](#baseline-phase-11). No operational validation, hardware
timing, safety, compliance or product-line admission is claimed.

## Authoritative frame

- [Baseline record (`BL-EE-001-P11`)](../../configuration-management/baselines/bl-ee-001-p11.md):
  accepted `INC-EE-001` scope, `EE-CONFIG-001` configuration, and retained
  `ee-s2-20261129` evidence (`VC-EE-001` to `VC-EE-010`, `EVID-EE-001` to
  `EVID-EE-019`). Points to the archived SysML model at commit `1ff71fdc`.
- [Living E/E vehicle-network model](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_system.sysml):
  consolidated System 1 framing, active gaps, assumptions, and concerns.
- [Living E/E operational context](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_operational_context.sysml):
  consolidated operational context and scenarios of the vehicle network.
- [Living E/E verification model](../../textual-notation-of-model/packages/shared-assets/verification/ee_verification.sysml):
  consolidated System 2 verification cases (`VC-EE-011` to `VC-EE-023`),
  `eeBenchRuntimeTopology`, and retained `BL-EE-002-P11` evidence.
- [Living E/E views](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/VIEWS.md):
  generated model review views, not a runtime architecture claim.
- [Upstream provenance](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/upstream.md):
  the public sources read for the
  [route through a zone controller](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/upstream.md#zone-controller-route),
  and what each of them supports.

Orkun Yilmaz owns the increment. One identity covers phases 0 to 11.
Verification on a virtual vehicle belongs to Phase 10 of this increment. A
readiness probe comes before the architecture rests on what it tests.

The increment builds on the driving command of the [driver-assistance
increment](driver-assistance-increment.md), whose form that increment fixes at
its baseline. That baseline increment states no cadence of the command as
such. It takes the driving command as that increment fixes it and changes none
of its criteria or verdicts. The stop response on lost commands comes from the
[closed-loop driving increment](closed-loop-driving-increment.md), and the
safety path from the [middleware
requirements](../../textual-notation-of-model/packages/shared-assets/platform-software/platform_software_needs_requirements.sysml).
None of them asks these properties of a vehicle network; Phase 5 of this
increment derives its own requirements from them.

## The engineering question

> Suppose the actuation is an ECU on a CAN bus at the edge of a zonal vehicle
> network. In that setting, does the path of the driving command keep the
> properties the model asks of command paths in earlier increments? This
> question applies across that network on two routes. One route goes through
> the Ethernet backbone and a zone controller; the other goes over a direct
> link from the central computer. The model asks three properties in earlier
> increments. First, the actuation can detect command loss, delay, repetition
> or corruption, which REQ-DRIVING-039 asks on the Eclipse S-CORE path.
> Second, a stop response follows when no valid command has reached the
> actuation for 200 ms of simulation time. REQ-DRIVING-028 asks that property
> of the closed-loop driving system. Third, no uncontrolled emergency
> intervention command comes from a failure of the non-safety middleware
> integration path. REQ-MW-006 asks that property of each member product. For
> the driving command, the driver-assistance increment places a share of that
> requirement at the actuation: to apply no command that the actuation rejects.
> The model asks none of these properties of a vehicle network. Phase 5
> derives the requirements of this increment from them. A verdict for each
> requirement of the increment on each route, on a virtual vehicle, answers
> this. A run in which commands arrive does not.

The increment supports one decision: whether the product line admits this
zonal vehicle network, with its driving-command route, as its reference
vehicle network. Later topologies vary from that reference vehicle network.
The other two options are to admit it with named changes or to not admit it.
The decision rests on executed cases with a pass or a fail for each
requirement of the increment on each route. A fail is a result to record. It
is no reason to change a scenario or a criterion until the network passes.

## What the increment judges

| In scope | Out of scope |
|---|---|
| One vehicle-network topology: one central computer, two zone controllers, one Ethernet backbone between them, and a CAN bus at each zone edge. It also includes a direct link from the central computer to the actuation ECU that passes no zone controller. | Claims on the timing of the vehicle network, such as latency and jitter budgets, and time synchronisation between its nodes. |
| The driving command of the driver-assistance increment, down from its source on the central computer to an actuation ECU on CAN. | Traffic shaping, and the behavior of the command under competing load on the network. |
| Two routes of the driving command to the actuation ECU: through the Ethernet backbone and a zone controller, and over the direct link. | Diagnostics and software update of the ECUs through the zone controllers. |
| Vehicle-network faults on the command route are in scope. These faults are one route link going down, and a command lost, delayed, repeated or corrupted on its way. | Security hardening: segmentation, authenticated messages and link protection. |
| Evidence is a pass or a fail for each increment requirement on each route, on a virtual vehicle, from replaying a recorded command stream. Each verdict is bound to the route, the topology, the configuration and the revision that ran. | Redundancy, the operation of the vehicle after the loss of a whole zone, and power modes such as sleep and wake. |
| | A second topology, and any variability of the E/E architecture in the product line. |
| | Sensor data, such as the vehicle speed, up from an ECU on CAN to the central computer. |
| | Closed loop with a driving simulator through the vehicle network. |
| | Effects of hardware: the physical layer, bit timing on CAN and the timing of microcontrollers. |
| | Any safety argument, including freedom from interference, and any compliance, type approval or certification claim. |

The scope is one topology that holds both routes, one configuration and at
most ten requirements. Phase 5 derives those requirements from the needs of
Phase 4 and from REQ-DRIVING-028, REQ-DRIVING-039 and REQ-MW-006. A time limit
of a requirement counts on the clock of the virtual vehicle. A verdict on that
limit is no timing claim for a vehicle network.

## Concerns (Phase 1)

A verdict is only useful if it answers the questions of the people who rely on
it. Phase 1 names those questions: one concern per question of the in-scope
items, held by the parties whose interest it states. The vehicle occupants and
the road users hold their own concern beside the engineering roles. Each
concern is typed by the SAF concern that asks its question, and its text names
the view of a later phase that answers it. The framing viewpoint frames all
six, and a view of a later phase that answers a concern frames it as well.

- **The driving command, operational part:** `eeVehicleCommandConcern`. The
  vehicle acts on the driving command that its central computer gives,
  whichever route the command takes. It acts on no command that a fault of the
  network has made invalid. No safety, timing or performance claim for a
  vehicle network follows from it. Operational capability; vehicle occupants
  and road users. Answered by the operational story of Phase 2.
- **The topology:** `eeTopologyStructureConcern`. Which elements make up the
  one topology, and the role of each. Those elements are the network side of
  the central computer, the backbone, and the two zone controllers as gateways
  to CAN. They also include the CAN bus of each zone, the direct link and the
  actuation ECU. The lifecycle decision is whether the product line admits
  this topology as its reference vehicle network. Physical structure; system
  architects and product-line engineers. Answered by the physical structure
  definition of Phase 8.
- **The command on the network:** `eeCommandItemConcern`. Which exchange item
  carries the command on the backbone, through a zone controller and on CAN.
  It also asks whether each keeps the command parts by which the actuation
  detects loss, delay, repetition or corruption. The form of the command is
  the one that the driver-assistance increment fixes at its baseline.
  Physical-logical item mapping; systems engineers and safety experts.
  Answered by the view of the claimed path in Phase 8.
- **The two routes:** `eeCommandRouteExchangeConcern`. Which elements exchange
  the command on each route, through a zone controller or over the direct
  link. It also asks the boundary interface by which the command enters the
  network from the Eclipse S-CORE path. Neither route is taken as given.
  Physical internal exchange; system architects and systems engineers.
  Answered by the view of the claimed path in Phase 8.
- **Faults of the network:** `eeNetworkFaultResponseConcern`. The sequence
  from each fault on the route to its detection at the actuation and the
  response there. The faults are a link that goes down, or a command lost,
  delayed, repeated or corrupted. That sequence stays independent of the
  elements that realize it. System process; safety experts and systems
  engineers. Answered by the system process of Phase 6.
- **Verdicts:** `eeRouteVerdictConcern`. A pass or a fail for each requirement
  on each route, bound to the route, the topology, the configuration and the
  revision that ran. A verdict holds for the software testbed only and is no
  timing claim for a vehicle network. Argumentation assurance; product-line
  engineers and verification engineers. Answered in Phase 10.

The Phase 1 gates check that each concern has native stakeholders and a frame,
and that one concern is not the boundary concern. They do not judge whether
the stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context and story (Phase 2)

Phase 2 draws the boundary that Phase 0 states and does not move it. One
operational context holds the vehicle network as a black box. Inside the
vehicle network sit the network side of the central computer, the Ethernet
backbone and the two zone controllers. A CAN bus in each zone, the direct link
and the actuation ECU also sit inside. Around it: the source of the driving
command (`DrivingCommandSource`), the Eclipse S-CORE path and the vehicle,
which takes the applied command and sends nothing back. The command crosses
the boundary once in, from the S-CORE path, and once out, to the vehicle. The
central computer lies across the boundary, so the context draws no part for
it. The testbed, the replay, the fault injection, the vehicle model, the
records and the evaluators stay in `eeVerificationEnvironment`.

It imports two names of the operational context of the driver-assistance
increment, `DrivingCommand` and `SCORECommandAndWarningPath`: names, not the
form of the command. The form of the command is the one that the
driver-assistance increment fixes at its baseline
(`asmEECommandFromDrivingBaseline`). That baseline states no cadence of the
command as such.

The story holds four scenarios. `SC-EE-001` carries the command through a zone
controller, and `SC-EE-002` carries it over the direct link. `SC-EE-003`
covers a command that is lost, delayed, repeated or corrupted on either route.
`SC-EE-004` covers a link of the route going down, after which the vehicle
gets the stop response. The stop response comes from the engineering question
and REQ-DRIVING-028 of the closed-loop driving increment. It does not come
from the driver-assistance increment, whose adapter has no stop response
(`gapEEActuationEnd`). The criteria and their limits are fixed with the
requirements in Phase 5, and the verdict for each route comes from Phase 10.
No timing, safety or compliance claim for a vehicle network is made.

The context view frames `eeArchitectureContextConcern`. The story view frames
`eeArchitectureStoryConcern` and the Phase 1 concern
`eeVehicleCommandConcern`, which the story answers.

## Capability classification (Phase 3)

The increment adds no characteristic that distinguishes member products. Its
[capability classification](../../configuration-management/baselines/bl-ee-001-p11.md)
records no feature candidate and no deferred scope. Core elements are common
by default and get no record.

- **The topology:** one topology for one configuration. A second topology and
  any E/E variability are out of scope. No member of the product line holds a
  vehicle network.
- **The two routes:** a design alternative inside that topology; the increment
  judges both, and its lifecycle decision names the route of the reference
  vehicle network. No member differs by its route.
- **The driving command and its source:** the command is that of the
  driver-assistance increment, and what gives it is that increment's to
  classify. Eclipse S-CORE is a feature of the feature model. The command
  source, the S-CORE path and the vehicle get no feature from this increment.
- **Faults, verdicts and the medium of the direct link:** faults and verdicts
  are requirements and evidence of Phases 5 and 10. The direct-link medium is
  a choice of Phases 6 to 8. None of them is a feature. **The vehicle-target
  compute family:** the deferred vehicle runtime variability of the governed
  scope; the increment selects no compute target.
- **Scope decisions** (`gapEENetworkInProductLine`): three questions stay open
  for the lifecycle decision. One is whether the governed scope takes the
  reference vehicle network as common content. Another is what that means for
  the AEBS emergency path and the brake hand-off. The third is whether later
  topologies enter the scope as deferred variability. This increment admits
  nothing.
- **The platform stack and the network boundary**
  (`gapEEStackAndNetworkBoundary`): they get no feature from this increment.
  How the central computer's network side relates to the SoC and the platform
  stack's hardware layer stays open for Phases 6 to 8. Whether Phase 8
  allocates a node of the network to the vehicle-target family is open for
  Phase 8.

The one blocking check of Phase 3 evaluates the characteristics recorded.
Because this phase records none, the Method Check reports Phase 3 as having
nothing to evaluate. Review judges the classification.

## Stakeholder needs (Phase 4)

The [stakeholder
needs](../../configuration-management/baselines/bl-ee-001-p11.md)
say what the parties of the Phase 1 concerns expect of the vehicle network.
Each need is held by the parties it serves and leads its source with the
concern it comes from. Each has one planned stakeholder review on the Phase 2
scenarios it covers, carried out by the roles that check the answer.

- `NEED-EE-001`: the network carries the driving command of the central
  computer to the actuation ECU on each route of the command. Vehicle
  occupants and road users. Reviewed by `SC-EE-005` on `SC-EE-001` and
  `SC-EE-002`.
- `NEED-EE-002`: the network applies to the vehicle no driving command that a
  fault of the network made invalid on its way. Vehicle occupants and road
  users. Reviewed by `SC-EE-006` on `SC-EE-003` and `SC-EE-004`, which also
  asks whether a response followed when no valid command reached the actuation
  ECU, and which.
- `NEED-EE-003`: each run identifies the route that carried the command and
  the topology and the revision of the network that ran. Verification
  engineers and product-line engineers, who use the run identity in their own
  work. Reviewed by `SC-EE-007` on all four scenarios.

Four concerns get no need of their own. Two cover the topology and the
elements that exchange the command on each route. The other two cover the
exchange items that carry it and the sequence from a fault to its response.
Their roles check the answer rather than use it, as in the stakeholder needs
of the driver-assistance increment. Each concern is therefore a question for a
planned review. `NEED-EE-001` names the first two in its source, and
`SC-EE-005` asks them. `NEED-EE-002` names the other two, and `SC-EE-006` asks
them. No need states a number. Phase 5 derives the requirements, their limits,
and the network's share in the response when no valid command arrives, after
REQ-DRIVING-028 of INC-DRIVING-001. The form of the command comes from the
baseline of the driver-assistance increment, which states no cadence of the
command as such. Phase 5 states that input contract in its requirements.

`tests/test_ee_architecture_needs_requirements.py` pins the needs, their
holders and sources, the planned reviews and their scenarios, and the wording
a need may not use. The Phase 4 gates check that each need has a statement, a
stakeholder, a source, a rationale and a planned review. Review judges whether
the needs are the right ones.

## Requirements (Phase 5)

The
[requirements](../../configuration-management/baselines/bl-ee-001-p11.md)
state what the vehicle network shall do and how each is verified. Each has one
subject, the vehicle network, derives from one need, and has one verification
method and its success criteria. They derive from the Phase 4 needs and from
REQ-DRIVING-028, REQ-DRIVING-039 and REQ-MW-006, and the scope caps them at
ten. A time limit counts on the clock of the virtual vehicle and makes no
timing claim for a vehicle network.

- `REQ-EE-001`: both routes in one topology. From `NEED-EE-001`, by
  inspection; a design constraint.
- `REQ-EE-002`: driving commands only from the Eclipse S-CORE path. From
  `NEED-EE-001`, by test; a design constraint.
- `REQ-EE-003`: the commands of a run only through the elements of its route.
  From `NEED-EE-001`, by test; a design constraint.
- `REQ-EE-004`: in each run, the delivery to the actuation ECU of each command
  that no fault affects, once, in its order and unchanged. From `NEED-EE-001`,
  by test; functional.
- `REQ-EE-005`: in a run without a fault, each command carried from the
  boundary interface to the actuation ECU within 50 ms of simulation time.
  From `NEED-EE-001`, by test; a performance requirement.
- `REQ-EE-006`: each valid command applied until the stop response starts.
  From `NEED-EE-001`, by test; functional.
- `REQ-EE-007`: each element passes on the issue time, the sequence count and
  the check value as it received them, computing none anew. From
  `NEED-EE-002`, by analysis; a design constraint.
- `REQ-EE-008`: until the stop response, the vehicle gets only the last valid
  command applied. From `NEED-EE-002`, by test; functional.
- `REQ-EE-009`: the stop response once more than 200 ms of simulation time
  pass without a valid command. From `NEED-EE-002`, by test; functional.
- `REQ-EE-010`: the network identity recorded before the first command of each
  run. From `NEED-EE-003`, by test; functional.

The Phase 5 decisions, each with its reason in the rationale of the
requirement that it shapes:

1. A valid driving command is one that the actuation adapter of the
   driver-assistance increment would accept. Its check value holds, and its
   sequence count is one more than the reference count. Its issue time is no
   more than 100 ms of simulation time old. That age is measured at arrival
   instead of the newest world time of that adapter.
2. One lost or corrupted command costs two. At one command each 100 ms, valid
   commands on either side of the gap are issued 300 ms apart. The stop
   response follows, although REQ-DRIVING-028 reads two missed commands as a
   path giving no more commands. Only one edge case produces an exact 200 ms
   span with no stop response. That edge case requires the valid command
   before the gap to take the whole 100 ms. It also requires the valid
   command after the gap to take none. Accepting the command after a gap
   would put the span at 200 ms plus their arrival-time difference. Whether
   the stop response follows would then depend on that difference and on the
   testbed clock step. A delay that only just makes a command late would put
   the span at exactly 200 ms under either rule. The run set therefore delays
   the command by 300 ms, after which the stop response follows on every
   clock.
3. The stop response starts once more than 200 ms of simulation time pass
   without a valid command. A command that arrives exactly at 200 ms therefore
   still counts. A run without a fault can leave exactly 200 ms between two
   valid commands.
4. The vehicle network gets 50 ms of simulation time from the boundary
   interface to the actuation ECU. That share is half of the delay limit. A
   run is judged only when the path to the boundary interface keeps the other
   half.
5. From the baseline, the cadence is at most one command each 100 ms of
   simulation time. The front camera produces one image each 100 ms. That
   gives one plan per frame with a result and one command per plan. A command
   carried within 50 ms arrives before the next, so the cadence needs no
   requirement of its own.
6. The stop response gives a deceleration of 4 m/s² with steering held until
   the run ends. Before any valid command arrives, it holds 0° of steering.
   The actuation ECU therefore needs no vehicle speed. Under that stop
   response, the vehicle model is to keep the vehicle at standstill.
7. Analysis of the realization and the fault-run records verifies the
   detection parts. A test cannot tell a new check value over unchanged parts
   from the one taken.
8. The run set names every run that the criteria judge. On each route, it
   includes one run without a fault and one run for each link going down. It
   also includes one run for each of the four command faults on each link. In
   each delay-fault run, the delay holds the command for 300 ms. Each run ends
   100 ms after the path gives its last command. That lets the last command
   arrive so a run without a fault ends without the stop response.
9. The four concerns that are reviewer questions each get requirements.
   `REQ-EE-001` and `REQ-EE-003` cover the topology and the elements of each
   route. `REQ-EE-007` covers the exchange items. `REQ-EE-008` and
   `REQ-EE-009` cover the sequence from a fault to its response.
10. `REQ-EE-002` names the Eclipse S-CORE path, so Phase 9 links it to the
    feature `eclipseSCORE`. The other requirements carry no link of their own.

A comment about `gapEEActuationEnd` records what Phase 5 fixes of that gap and
what stays open. A comment about `gapEEBenchPlatform` and
`gapEERecordedCommandStream` records what the criteria ask of the testbed.
`tests/test_ee_architecture_requirements.py` pins the requirements, their
derivations, the terms, the two comments and the table. The Phase 5 gates
check that each requirement has a statement, one subject, a derivation from a
need and one verification method. Review judges whether the requirements are
the right ones.

## Functional architecture (Phase 6)

Phase 6 breaks the vehicle network into five functions in
DE4SDV_EEArchitectureFunctionalArchitecture: recordNetworkIdentity,
takeDrivingCommand, carryDrivingCommand, checkDrivingCommand and
applyDrivingCommand. Eight of the ten requirements of Phase 5 are allocated to
them. takeDrivingCommand carries REQ-EE-002; carryDrivingCommand carries
REQ-EE-004, REQ-EE-005 and REQ-EE-007; checkDrivingCommand and
applyDrivingCommand share REQ-EE-006 and REQ-EE-008; applyDrivingCommand
carries REQ-EE-009; and recordNetworkIdentity carries REQ-EE-010. REQ-EE-001
and REQ-EE-003 constrain the structure that realizes the functions, so Phases
7 and 8 carry them by the elements that they place.

The functions do not depend on the route. The stop response is a state of
applyDrivingCommand. As the operational context of Phase 2 says, it leaves on
the same output as the applied command. The actuation ECU gives it itself, as
INC-DRIVING-001 does at its own actuation. checkDrivingCommand stands apart
from the application because Phase 5 leaves open which element detects and
rejects a command. Phase 7 gives each function to a logical element.

EEVehicleNetworkSystemProcess runs the network between the parts of the Phase
2 context: the command source, the Eclipse S-CORE path and the vehicle, bound
by reference. Its documentation holds the sequence from a fault to the stop
response, which answers eeNetworkFaultResponseConcern. EEActuationStates holds
the three states of the actuation ECU in a run. The boundary has one input
port whose item specializes the driving command of the driver-assistance
increment. Its one output port carries only the steering angle and the
acceleration.

Five views show it: the function breakdown, the requirement by function
matrix, the system process, the state table and the functional interfaces.
Left open for Phases 7 and 8: which element checks a command and where each
element takes the simulation time. Three open items remain for Phase 8, which
chooses the technology. They are how a zone controller repacks the command,
whether the command fits a CAN frame, and the medium of the direct link.

By the startup identity readback decision of 2026-11-29, recordNetworkIdentity
takes startup identity reports (EEElementIdentityReport) from
carryDrivingCommand and checkDrivingCommand. It collects them before the
vehicle network takes the first driving command of each run. The network
identity record therefore covers every element of the run without adding a
function or changing the boundary.

## Logical architecture (Phase 7)

Phase 7 gives the vehicle network three logical elements in
DE4SDV_EEArchitectureLogicalArchitecture. EEVehicleNetworkLogicalSystem
specializes the functional boundary of Phase 6, so it keeps its two ports.
Each of the five functions is allocated to the logical element that carries
it. On 2026-11-26 the owner chose three logical elements for the five
functions. Functions share a logical element when nothing requires them to be
separately placeable. They split where a requirement constrains the exchange
between them, or demands that one keeps working when the other does not.

- eeIdentityRecorder carries recordNetworkIdentity (REQ-EE-010). The record
  covers the software and configuration of both other logical elements. It
  also comes before the first driving command of each run is taken. For both
  reasons, it stands alone. By the startup identity readback decision of
  2026-11-29, it takes startup identity reports from the command carrier and
  the actuation end. It collects them before the first driving command of
  each run is taken.
- eeCommandCarrier carries takeDrivingCommand and carryDrivingCommand
  (REQ-EE-002, REQ-EE-004, REQ-EE-005 and REQ-EE-007). Nothing asks the taking
  and the carrying to be placed apart.
- eeActuationEnd carries checkDrivingCommand and applyDrivingCommand
  (REQ-EE-006, REQ-EE-008 and REQ-EE-009). It keeps working when the carriage
  delivers nothing. By REQ-EE-009, the stop response starts there once more
  than 200 ms of simulation time pass with no valid driving command reaching
  it. So it stands apart from the command carrier. The check stays with the
  application because Phase 5 judges a driving command valid as it reaches the
  end of its route. Both functions also share REQ-EE-006 and REQ-EE-008.

The driving command enters by one delegation to the command carrier, the one
input that REQ-EE-002 keeps. Carried driving commands go from the command
carrier to the actuation end, constrained by REQ-EE-004, REQ-EE-005 and
REQ-EE-007. By the startup identity readback decision of 2026-11-29, the
command carrier and actuation end each give a startup identity report. They
send those reports to the identity recorder before the first driving command
of each run is taken. The applied command leaves from the actuation end.
REQ-EE-001 and REQ-EE-003 constrain the topology and the routes, so Phase 8
carries them by the elements that it places on the routes. Of the two
questions that Phase 6 left open, Phase 7 settles which element checks a
driving command: the actuation end. Where each element of the routes takes the
simulation time stays with Phase 8.

Three views show it: the logical structure, the function by logical element
matrix and the internal exchange.

## E/E realization (Phase 8)

Phase 8 realizes the vehicle network in two packages. The first is the
[E/E realization](../../configuration-management/baselines/bl-ee-001-p11.md),
DE4SDV_EEArchitecturePhysicalEERealization: the nodes, the links and the
frame on them. The software realization, with the software of each node,
follows a change to the method that relates software to a node. On
2026-11-26 the owner decided this split. The network side of the central
computer puts each driving command straight into one CAN FD frame. That frame
reaches the actuation ECU unchanged on either route. By the startup identity
readback decision of 2026-11-29, the actuation zone controller and actuation
ECU also send startup identity reports for REQ-EE-010. Before the first
driving command of each run, they send those reports back to the network side
over the existing links.

- The central computer, the two zone controllers and the actuation ECU are
  typed as vehicle compute nodes. That typing claims no board, no operating
  system and no qualification. Of the central computer only its network side
  is an element of the vehicle network, and it carries the identity recorder
  and the command carrier. It takes each driving command from the Eclipse
  S-CORE path at the boundary interface, reads the vehicle's clock and builds
  the frame. Before the first driving command of each run it collects the
  remote startup identity reports and records the network identity.
- The zone controller of the actuation ECU's zone carries the command
  carrier on the route through a zone controller. It takes the frame out of
  its IEEE 1722 packet from the Ethernet backbone and puts it on the CAN FD
  bus of its zone. It repacks nothing. At startup before the first driving
  command, it sends its own startup identity frame onto the Ethernet backbone
  to the network side. On the zone route, it also sends the actuation ECU's
  startup identity frame. It places each frame inside an IEEE 1722 packet.
- The actuation ECU carries the actuation end. It reads the vehicle's clock
  when a frame arrives, checks the frame, applies each valid driving command
  and gives the stop response. At startup before the first driving command, it
  sends its startup identity frame onto the route of the run. Depending on
  that route, it uses the CAN FD bus of its zone or the direct link.
- The Ethernet backbone, the zone's CAN FD bus, and the direct link (a CAN FD
  link) carry the command and startup identity frames. They compute nothing.
  The other zone controller and its CAN FD bus lie on neither route and carry
  no logical element and no item.

The frame keeps the five parts of the command of Phase 6. Its steering angle
and acceleration are typed by the two DE4SDV_VSS_Extensions command signals
of the driving increments. The issue time, the sequence count and the check
value are protocol fields, no vehicle signal. The startup identity frames and
packets carry only build and configuration metadata before the first driving
command. They carry no vehicle signal, no sensor data and no runtime
diagnostics or software update. Eleven signal mappings record the items at the
crossings, and two dependencies from the physical system carry REQ-EE-001 and
REQ-EE-003. Three gaps state what is not settled. One is the second
declaration of the central computer in the HMI display realization
(`gapEECentralComputerHandover`). The other two are the configuration files
named by role only (`gapEEConfigurationNamedByRole`) and the software of the
nodes (`gapEENodeSoftwareOpen`). On the bench the testbed stands in for each
element; whether it carries CAN FD is a question for Phase 10.

Three views show it: the structure as a tree, the logical elements by node
as a matrix, and the two routes as an interconnection. The interconnection
view also shows the item on each part of the way.

`tests/test_ee_architecture_physical_ee_realization.py` pins the elements,
their ports and routes, the allocations, the mappings, the views and this
section.

## Software realization (Phase 8)

The second Phase 8 package is the
[software realization](../../configuration-management/baselines/bl-ee-001-p11.md),
DE4SDV_EEArchitecturePhysicalSoftwareRealization. It defines the software
elements, execution layers and local node-level HAL boundaries placed on the
compute nodes declared by the E/E realization. It imports the compute nodes of
DE4SDV_EEArchitecturePhysicalEERealization and declares none of them again. It
assigns each software element to its compute node by a typed
SoftwareToNodeAssignment allocation (structural placement only). On 2026-11-29
the owner chose local node-level HAL boundaries inside this package without
changing DE4SDV_SDVPlatformStack. That decision also chose startup identity
readback for REQ-EE-010 and motion set-points across the actuation output HAL
without vehicle speed input.

- EENetworkIdentityRecorderService carries eeIdentityRecorder on the central
  computer's main-side OSPlatformLayer and EclipseSCORE layers above
  EECentralNetworkHAL. Before the first driving command of each run, it
  collects the remote startup identity reports and writes the run's network
  identity record file. It then releases a local readiness signal to
  EENetworkGatewayService.
- EENetworkGatewayService carries eeCommandCarrier on the central computer's
  main-side OSPlatformLayer and EclipseSCORE layers above
  EECentralNetworkHAL. After the readiness signal, it takes each
  DrivingCommandEventPayload from the Eclipse S-CORE path and reads the
  vehicle clock through EECentralNetworkHAL. It then sends one EECommandFrame
  unchanged onto the Ethernet backbone (inside an IEEE 1722 packet) or the
  direct link.
- EEZoneGatewayFirmware carries eeCommandCarrier on the actuation zone
  controller's MCU-class EEEmbeddedRuntimeLayer above EEZoneNetworkHAL. It
  unpacks each driving-command packet onto the zone CAN FD bus unchanged
  (REQ-EE-007). Before the first command, it encapsulates startup identity
  frames onto the Ethernet backbone.
- EEActuationControlFirmware carries eeActuationEnd on the actuation ECU's
  MCU-class EEEmbeddedRuntimeLayer above EEActuationNetworkHAL and
  EEActuationOutputHAL. It sends its startup identity frame on the active
  route and validates incoming command frames against arrival time, sequence
  count and check value. Across EEActuationOutputHAL, it hands steering angle
  and acceleration motion set-points (EESwActuatorMotionSetpoint, typed by
  DE4SDV_VSS_Extensions) to smart low-level vehicle actuators. Alternatively,
  it hands the latched 4 m/s² stop response across EEActuationOutputHAL to
  those actuators.

Four SoftwareToNodeAssignment allocations place those four software elements
onto eeCentralComputer, eeActuationZoneController and eeActuationECU;
eeOtherZoneController lies on neither route (REQ-EE-003) and receives no
software assignment. Six software-contract signal mappings record VSS typing
at the software ports and non-signal protocol or configuration metadata. Two
gaps record what stays open for Phases 9 and 10: concrete OS, RTOS and board
selection (`gapEESwRuntimeNotSelected`) and runnable source implementation
(`gapEESwImplementationOpen`).

Three views show it: the software and HAL structure as a tree, and the logical
elements by software element as a matrix. The third shows the software and HAL
exchange paths as an interconnection.

`tests/test_ee_architecture_physical_software_realization.py` pins the
software elements, local HAL boundaries, ports, connections, compute-node
assignments, signal mappings, views and this section.

## Variability and configuration (Phase 9)

Phase 9 defines the configured product `EE-CONFIG-001` in
[variability and configuration](../../configuration-management/baselines/bl-ee-001-p11.md),
`DE4SDV_EEArchitectureVariabilityConfiguration`. Because Phase 3 adds no
feature-model delta and no feature expresses the vehicle network, Phase 9
reuses the existing VisionPilot S-CORE reference configuration
(`driverAssistanceVisionPilotSCOREReference`). It changes no feature,
constraint, shared asset, configuration, receipt or projection. The configured
product (`EEVehicleNetworkVisionPilotSCOREConfiguredProduct`) specializes
`ProductLineConfiguredProduct` and no member-product type, and binds
`receiptSha256` to the committed receipt of `sdv_product_line.receipt.json`
(`ef8c84d6...`).

- **Composition and bindings:** `EE-CONFIG-001` composes the generated
  platform-stack projection (`DriverAssistanceVisionPilotSCOREReference`),
  the Phase 8 E/E topology (`EEVehicleNetworkPhysicalSystem`) and the Phase 8
  software realization (`EEVehicleNetworkSoftwareSystem`). Two bindings link
  the central computer's referenced main-side layers (`eeSwCentralOS` and
  `eeSwCentralSCORE`) to the selected Linux operating system and Eclipse
  S-CORE middleware. The microcontroller embedded runtime layers
  (`eeSwZoneRuntime`, `eeSwActRuntime`) stay unbound because the platform
  stack models one central SoC and has no MCU layer
  (`gapEESwRuntimeNotSelected`).
- **Rule 5 feature links (dependency form):** `eeVehicleNetworkSystem`
  carries no feature link because Phase 3 classes the vehicle network as
  common-candidate content. Only `REQ-EE-002` names the Eclipse S-CORE path,
  so `DE4SDV_EEArchitectureNeedsRequirements` declares its dependency
  (`reqCommandsOnlyFromSCOREPathOnEclipseSCORE`) on `eclipseSCORE`. The other
  nine requirements carry no feature link.
- **Inherited gaps:** `EE-CONFIG-001` traces to both Phase 8 realizations and
  inherits four product-side open gaps (`gapEECentralComputerHandover`,
  `gapEEConfigurationNamedByRole`, `gapEESwRuntimeNotSelected` and
  `gapEESwImplementationOpen`). The System 2 bench gaps (`gapEEBenchPlatform`
  and `gapEERecordedCommandStream`) stay outside System 1.

Two tree views show it: the product-line configuration selections and the
product-model assembly of `EE-CONFIG-001`.

`tests/test_ee_architecture_variability_configuration.py` pins the configured
product, bindings, receipt digest, rule-5 link, inherited gaps, views and
this section.

## Verification and evidence (Phase 10, slice 10a)

The first slice of Phase 10 defines the verification cases and planned
assurance structure in
[verification and evidence](../../configuration-management/baselines/bl-ee-001-p11.md),
`DE4SDV_EEArchitectureVerificationEvidence`. Ten cases (`VC-EE-001` to
`VC-EE-010`), one per requirement of `INC-EE-001`, check the pre-agreed
success criteria of Phase 5 without adding criteria of their own. They bind
their subject to the vehicle network realization inside `EE-CONFIG-001`.

- **Methods and coverage:** `VC-EE-001` inspects the Phase 8 realizations and
  run-set configuration files (`REQ-EE-001`). `VC-EE-007` analyzes both the
  Phase 8 realizations and retained `SC-EE-003` fault-run records
  (`REQ-EE-007`). The other eight cases (`VC-EE-002` to `VC-EE-006` and
  `VC-EE-008` to `VC-EE-010`) test judged run records across `SC-EE-001` to
  `SC-EE-004`. Those test cases cover both routes (`zoneControllerRoute` and
  `directLinkRoute`), with `VC-EE-005` scoped to fault-free runs (`SC-EE-001`
  and `SC-EE-002`).
- **Verdict discipline and record schemas:** each case runs a
  collect -> process -> evaluate pipeline mapping six outcomes onto native
  `VerdictKind` (`pass`, `fail`, `inconclusive`, `error`). Missing, partial
  or unjudged runs yield `inconclusive`, never `pass`. Two schemas
  (`RetainedEEVehicleNetworkRunEvidence` and
  `RetainedEEVehicleNetworkRealizationInspection`) define the retained
  records. Slice 10b binds 19 retained records (`EVID-EE-001` to
  `EVID-EE-019`) from campaign `ee-s2-20261129` at commit `95d63671`. All ten
  requirements carry `VVStatus::Completed`.
- **Assurance claims and recorded environment:** five claims and five
  arguments cover the architecture and route-verdict concerns. Eight
  counter-claims pair with them, bound to the framing non-claims and open
  gaps. Residual bench limits stay recorded in
  `gapEEVerificationEnvironmentOpen` for Phase 11 disposition; operational
  validation of the stakeholder needs stays planned in Phase 4 (`SC-EE-005` to
  `SC-EE-007`).
- **System 2 bench deployment model:** `eeBenchRuntimeTopology` specifies the
  all-container virtual-vehicle topology, virtual CAN FD links and Eclipse
  S-CORE `mw::com` bindings inside SysML. It also specifies `REQ-EE-010`
  configuration roles and the retained `INC-DRIVING-002` stream binding
  (`slowerAt30FirstRunEvidence`). It references the Phase 8 System 1 nodes and
  links. Bench YAML and JSON manifests are therefore projected on demand from
  the model without committed copies.
- **Phase 10b retained evidence (`ee-s2-20261129`):** executed at merged
  commit `95d63671` (tree `3cac72dd`) across the complete 17-run Phase 5 run
  set. That run set covers 2 nominal runs, 12 `SC-EE-003` fault runs and 3
  `SC-EE-004` link-down runs across `eeEthernetBackbone`,
  `eeActuationZoneCANFDBus` and `eeDirectCANFDLink`.
  `vxedge 0.30.0 manifest validate` exited with code 0. An independent V&V
  audit verified all 243 raw archive checksums, raw logs, C++20 transit
  sources and clean-checkout hash reproduction. All ten cases (`VC-EE-001` to
  `VC-EE-010`) yield `passBoundedVerification` (`pass`) under unmodified
  `95d63671` evaluators (`require_full_run_set=True`). Machine-readable
  records live in
  [evidence/ee-s2-20261129](../../implementation/ee-architecture-bench/evidence/ee-s2-20261129/README.md).

One tree view (`eeArchitectureAssuranceView`, framing `eeRouteVerdictConcern`)
shows the assurance structure with the 19 retained evidence records.

`tests/test_ee_architecture_verification_evidence.py` and
`tests/test_ee_architecture_s2_evidence.py` pin the ten cases, verdict map,
retained records, claims, arguments, counter-claims, view and this section.

## Baseline (Phase 11)

`ee_architecture_framing.sysml` holds the baseline decision of the increment,
`eeArchitectureBaselineDecision` (BL-EE-001-P11). Each of the 14 gap records
across the increment packages states the disposition the baseline gives it.
The framing view shows the baseline decision beside the framing decision it
answers.

- **Accepted: the increment model, bench and bounded functional evidence.**
  The baseline accepts the SysML model of phases 0 to 10 (`EE-CONFIG-001`),
  the pure-SysML-projected bench at merged commit `95d63671`, and retained
  campaign `ee-s2-20261129`. Campaign `ee-s2-20261129` holds `EVID-EE-001` to
  `EVID-EE-019`, 17/17 runs, and 10/10 `pass` verdicts under unmodified
  evaluators and independent V&V audit. By the owner decision of 2026-11-30,
  the baseline retains the zonal vehicle-network topology with both routes as
  a candidate. It does not admit this topology as the reference vehicle
  network of the product line. Reference-network admission waits for a later
  increment running a productive E/E simulation. That simulation covers
  Ethernet timing, latency and jitter budgets, clock synchronization, and
  traffic shaping and competing load. It also covers sensor feedback,
  closed-loop driving, and the safety-path containment choice.
- **Known limits: accepted, open in this baseline.**
  `gapEEZoneRouteInVehicles`: public sources show no production vehicle whose
  brake command takes a route through a zone controller. Both routes yield
  functional `pass` verdicts on the virtual vehicle only.
- **Deferred to a later increment.**
  `gapEEVerificationEnvironmentOpen` covers residual bench limits: direct
  rootless `podman run` instead of `vxedge vehicle up`, and unit-test-only
  `kDelay` and zero-prior-command fallback coverage. It also covers
  single-host monotonic time, a single 50-command S1 slice, and productive E/E
  simulation scope. `gapEENetworkInProductLine` defers product-line scope
  admission following ADR 0014 change control. `gapEESafetyPathArchitecture`
  defers the safety-path choice and FFI containment criteria of GAP-MW-029.
  `gapEEBrakeHandoff` defers the AEBS brake ECU hand-off obligation, and
  `gapEECentralComputerHandover` defers HMI display realization importing the
  central computer node. `gapEESwRuntimeNotSelected` defers concrete System 1
  OS, MCU RTOS and vehicle-target hardware board selection.
- **Withdrawn at the baseline decision.**
  Seven gaps have premises that no longer hold after phases 5 to 10; their
  records stay so existing comments and references keep their subject. Those
  gaps are `gapEEActuationEnd`, `gapEEStackAndNetworkBoundary`,
  `gapEEBenchPlatform`, `gapEERecordedCommandStream`, `gapEENodeSoftwareOpen`,
  `gapEEConfigurationNamedByRole` and `gapEESwImplementationOpen`.

| Case | Verdict | Bounded evidence summary (`ee-s2-20261129` at `95d63671`) |
| --- | --- | --- |
| VC-EE-001 | pass | Inspection (`EVID-EE-018`) confirms one topology holding both routes and zero committed YAML/JSON copies. |
| VC-EE-002 | pass | All 17 runs confirm every command enters the vehicle network exclusively from Eclipse S-CORE `mw::com`. |
| VC-EE-003 | pass | Non-actuation zone controller records `livenessSeen=1` and zero actuation frames across all 17 runs. |
| VC-EE-004 | pass | Both nominal and all 15 fault runs isolate faults to the active route without cross-route contamination. |
| VC-EE-005 | pass | Nominal carriage stays within 50 ms on both routes (zone 1.068 to 2.431 ms, direct 0.472 to 1.549 ms). |
| VC-EE-006 | pass | Every valid command in both nominal runs is applied in order at the actuation ECU with exact payload parity. |
| VC-EE-007 | pass | Transit analysis (`EVID-EE-019`) and 12 fault runs confirm zero transit recomputation and intact live corrupted-frame pass-through with actuation rejection. |
| VC-EE-008 | pass | Actuation output records only the latest valid applied command in all runs; no invalid command is applied. |
| VC-EE-009 | pass | All 12 stop-triggering fault runs latch `-4.0 m/s^2` and hold the last valid steering angle within 200.108 to 201.121 ms of virtual-vehicle time. |
| VC-EE-010 | pass | Startup identity readback and SHA-256 digests match across all 7 source configs, 6 projected runtime artifacts and 4 binaries in all 17 runs. |

No hardware timing, safety, freedom-from-interference, on-road, compliance,
type-approval, certification, homologation or product-line admission claim
follows from this baseline. Every verdict holds for the executed virtual-vehicle
configuration only.

## What the framing already records as open

Each point is a gap of the model, in the model's own words.

- **The safety-path architecture** (`gapEESafetyPathArchitecture`). REQ-MW-006
  asks each member product to keep a failure of the non-safety middleware
  integration path from causing an uncontrolled emergency intervention
  command. It permits a middleware partition with a safety certification or a
  direct vehicle-command path. It leaves that choice and its containment
  criteria open per GAP-MW-029. That direct path routes the AEBS emergency
  intervention command around the middleware (ASM-MW-003, ASM-MW-028,
  REQ-MW-017). Specifically, it runs from the AEB node to the vehicle command
  gate on the Linux host. It is not one of the routes that this increment
  judges, and this increment does not carry that AEBS command. The routes that
  this increment judges lie after the middleware. Whether a verdict on them
  bears on that choice is open. The containment criteria stay open, and this
  increment makes no freedom-from-interference claim.
- **The zone route in vehicles** (`gapEEZoneRouteInVehicles`). The public
  sources in the folder's upstream record describe zone controllers as
  gateways or aggregators of input and output. They sit between the central
  computer and the sensors and actuators of their zone. None of these sources
  shows a production vehicle whose brake command takes a route through a zone
  controller. One source plans braking among the systems on the Ethernet
  backbone of a central architecture for 2028. Another places the brake
  actuators apart from the zone controllers. A third says that moving chassis
  control into the zones may need more time. Whether vehicles carry a driving
  command through a zone controller is open. So this increment judges that
  route and a direct link from the central computer, and takes neither as
  given.
- **The actuation end** (`gapEEActuationEnd`). In the driving benches the
  actuation end is an actuation adapter on the host that runs Eclipse S-CORE.
  The adapter of the closed-loop driving increment applies the stop response
  of REQ-DRIVING-028. The adapter of the driver-assistance increment rejects a
  command whose sequence count, check value or issue time fails, and has no
  stop response. It converts an accepted command into simulator control using
  the ego vehicle speed from the newest world snapshot
  (MAP-DRIVING-DA-COMMAND). This increment puts the actuation in an ECU on
  CAN. Four questions stay open in this framing. First, which element holds
  each of these duties. Second, where the actuation end obtains a vehicle
  speed if its command conversion needs one. Third, whether the driving
  command with its issue time, sequence count and check value fits a CAN
  frame. Fourth, whether a zone controller that repacks the command from
  Ethernet to CAN keeps end-to-end detection. This framing changes neither
  adapter.
- **The hand-off to the brake ECU** (`gapEEBrakeHandoff`). The AEBS
  realization records the hand-off from the vehicle interface to the brake ECU
  and actuator as an open integration obligation. It deferred the boundary of
  the brake ECU and actuator to INC-AEBS-008. INC-AEBS-008, the AEBS
  simulation deployment, uses a vehicle-dynamics test double and makes no
  brake ECU or actuator claim, so the obligation stays open. This increment
  carries the driving command of the driver-assistance increment to an
  actuation ECU on CAN, not an AEBS command. Whether a result of this
  increment meets that obligation for the AEBS is open, and this increment
  does not decide it.
- **The platform stack and the network boundary**
  (`gapEEStackAndNetworkBoundary`). The platform stack describes one SoC and
  keeps its hardware layer abstract. The execution-environment shared asset
  and its feature model describe one vehicle compute target, with an NXP and
  Zephyr candidate. VehicleNetworkBoundary of the AAOS SDV middleware boundary
  holds two Ethernet ports and no part. How the vehicle network of this
  increment relates to them is open for Phases 2 and 3. This framing changes
  none of them.
- **The vehicle network's place in the product line**
  (`gapEENetworkInProductLine`). The governed product-line scope has no
  element for the vehicle network. This increment admits no member and changes
  no scope decision. Phase 3 classifies the vehicle network against the scope
  as it then stands.
- **No bench for the vehicle network** (`gapEEBenchPlatform`). No bench of the
  repository runs a vehicle network with zone controllers, a backbone or CAN.
  The driving benches carry the vehicle control and the speed between hosts
  over a bench network. The testbed that stands for the vehicle network in
  this increment is not chosen. Its readiness probe, its cost, its host and
  whether it runs on one host are open.
- **The recorded command stream** (`gapEERecordedCommandStream`). The evidence
  replays a recorded stream of driving commands in the form that the
  driver-assistance increment fixes. Which recording gives that stream, and
  how the stream is bound to the revision that made it, is open.

The sources read for the route through a zone controller, and what each of
them supports, are in the
[upstream record](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/upstream.md#zone-controller-route).

## Boundaries

The vehicle network of one topology is a proposed **System 1** subject. It
holds the network side of the central computer, the Ethernet backbone, and two
zone controllers as gateways to CAN. Each zone has a CAN bus, and a direct
link passing no zone controller forms the other route. An actuation ECU
receives the command and acts on it. Two parts of **System 1** sit outside its
boundary, and neither is an enabler. One is the source of the driving command
on the central computer. The other is the Eclipse S-CORE path that carries the
command to the vehicle network. The software testbed that stands for the
vehicle network, its host, the command-stream replay and fault injection are
**System 2** enablers, not vehicle features. The model of the vehicle, the
records and the evaluators are also enablers, not vehicle features. The
testbed with its model of the vehicle is the virtual vehicle of this increment.

The testbed gives functional behavior, not hardware timing: a time that it
measures is the testbed's. It is no safety argument. Whether a verdict of this
increment bears on the choice of the safety-path architecture is open. The
containment criteria and any freedom-from-interference claim stay open.

## Next obligation and execution limits

The increment ended at its baseline decision. Use the Method Check of the
reviewed pull request to see the state of the model-content gates. It is not
proof that earlier engineering work is complete. Phase 3, the capability
classification, records no feature-model delta, and review judges it. Its one
blocking check has nothing to evaluate, so the Method Check lists Phase 3 as
vacuous, with a prompt for review. On 2026-11-18, the owner decided to run
Phases 1 to 3 before the baseline of the driver-assistance increment. This
increment carries that increment's driving command. After that baseline, the
owner decided on 2026-11-21 to start Phase 4 and on 2026-11-22 to go on with
Phase 5. The owner decided to go on with Phase 6 on 2026-11-24 and Phase 7 on
2026-11-25. On 2026-11-26, the owner decided to go on with Phase 8 in three
pull requests. On 2026-11-29, the owner decided to amend Phases 6 to 8 for
startup identity readback and author the software realization of Phase 8. That
2026-11-29 decision also proceeded with Phase 9 and completed Phase 10 (slices
10a and 10b). On 2026-11-30, the owner decided to close Phase 11 as a retained
candidate without reference vehicle-network admission. Later increments take
up what the baseline defers, including a productive E/E simulation. That
simulation covers Ethernet timing, latency and jitter budgets, clock
synchronization, traffic shaping and competing load. That simulation also
covers sensor feedback and closed-loop driving. Later increments also take up
the safety-path containment choice, the AEBS brake ECU hand-off and the HMI
central-computer import handover. They also take up System 1 runtime selection
and any product-line scope ADR following ADR 0014 change control.

The testbed is chosen after a readiness probe. Before a paid cloud run,
refresh the regional price, capacity and available credit. Before that run,
obtain the owner's authorization for the campaign and verify a bounded
shutdown with evidence exported first. Starting this increment launches no
compute and authorizes no spend.

## Check the framing change

Run `sysand sync`, `python scripts/check_repo.py`, `python
scripts/smoke_test.py` and `python -m pytest
tests/test_ee_architecture_framing.py
tests/test_ee_architecture_needs_requirements.py
tests/test_ee_architecture_requirements.py
tests/test_ee_architecture_functional_architecture.py
tests/test_ee_architecture_logical_architecture.py
tests/test_ee_architecture_physical_ee_realization.py
tests/test_ee_architecture_physical_software_realization.py
tests/test_ee_architecture_variability_configuration.py
tests/test_ee_architecture_verification_evidence.py
tests/test_ee_architecture_s2_evidence.py
tests/test_ee_architecture_baseline.py -q`. These are
repository and lexical checks, not SysML semantic validation and not runtime
verification. Use `python scripts/validate_sysml.py` where a licensed
validator is available, or request the maintainer-run **Privileged Syside
Validation** on the reviewed head. The framing view and its published diagram
come from that Syside run.

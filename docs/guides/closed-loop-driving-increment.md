# Closed-loop driving increment

DE4SDV needs to distinguish a driving function that actually influences vehicle
behavior from a prediction overlay on a separately driven car. This increment
proposes the former: real camera-based learned planning, a functional S-CORE
integration path, and an AAOS SDV application showing genuine plan/state/health.

**Status: baselined (Phase 11).** The baseline accepts the model of phases
0 to 10 and the bench as built, and accepts no evidence. Every verification
case is Not started, and the bench's verdicts are drafts. No driving-quality,
performance, safety or product-line admission claim follows; see
[Baseline (Phase 11)](#baseline-phase-11).

## Authoritative frame

- [Shared driving boundary](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_system.sysml):
  the candidate function, assumptions, gaps and concerns. Its story traces
  to the occupant's expectation of driving along the chosen route.
- [Original INC-DRIVING-001 scope and decisions](https://github.com/de4sdv/DE4SDV/blob/1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735/textual-notation-of-model/packages/features/driving/closed_loop_driving_framing.sysml):
  the charter, scope labels and historical decision. Verification owns the
  cloud campaign gap. ADAS/AD owns the candidate and its integration limits.
- [SysML operational context](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_operational_context.sysml):
  the system boundary, operational behavior and story. The
  [context and story views](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingoperationalcontextview)
  show the same driving system that performs the functions in ADAS/AD.
- [SysML capability classification](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_capability_classification.sysml):
  the Phase 3 feature candidate and the scope decisions it needs.
- [SysML needs and requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_needs_requirements.sysml):
  the Phase 4 stakeholder needs and Phase 5 requirements in ADAS/AD.
  The [four tables](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingneedsview)
  show the needs, planned reviews, requirements and verification criteria.
- [SysML functional architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_functional_architecture.sysml)
  and [logical architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_logical_architecture.sysml):
  the functions, interfaces and logical elements in ADAS/AD. See the
  [shared views](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingfunctionbreakdownview).
- [SysML physical/software realization](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_physical_software_realization.sysml):
  the Phase 8 software elements, their allocations, signal mappings,
  assumptions and gaps.
- [SysML variability and configuration](../../textual-notation-of-model/packages/features/driving/closed_loop_driving_variability_configuration.sysml):
  the Phase 9 configured product DRIVING-CONFIG-001, bound to the receipt
  of its feature configuration.
- [SysML verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/closed_loop_driving_verification_evidence.sysml):
  the shared cases, run record definition, claims and counter-claims.
  The [assurance view](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md#closedloopdrivingassuranceview)
  shows the supporting arguments. [BL-DRIVING-001-P11](../../configuration-management/baselines/bl-driving-001-p11.md)
  accepts no runtime evidence. Moving the cases changes no verdict.
- [Driving needs](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingneedsview)
  identify which clocks and which run records reviewers need. The
  [configuration views](../../textual-notation-of-model/packages/features/driving/VIEWS.md)
  still describe a candidate, not an admitted product.
- [Upstream provenance and questions](../../textual-notation-of-model/packages/features/driving/upstream.md).
- [Bench](../../implementation/closed-loop-driving-bench/README.md): the
  implementation the baseline accepts as built, with its claim boundary and
  known limits. Its verdicts are drafts, not evidence of record.

Orkun Yilmaz owns the increment. One identity covers phases 0 through 11.
CARLA closed-loop verification belongs to Phase 10 of this increment, with
readiness probes earlier in phases 6 through 8.

## Intended outcome

The learned planner's output must influence steering and acceleration through
the S-CORE functional path and a controller back to CARLA. A direct bypass or
CARLA autopilot with an AI overlay is not equivalent evidence. AAOS SDV
Core/Gateway/IVI consumes the real plan, vehicle state and health; display
rendering does not belong in the fast vehicle-control loop.

The proposed driving-function boundary is a candidate **System 1** subject.
CARLA, cloud hosts and evidence/capture instruments are **System 2** enablers,
not vehicle features. Phase 2 draws the boundary and the exchanges across it.
This framing does not modify the existing AEBS behavior. It does not admit an
automated-driving member under [the current scope decision](../architecture-decisions/0014-ratify-initial-aebs-product-line-scope.md).
It claims no production readiness, on-road suitability or safety approval.

## Timing and evidence boundary

The planning objective is at least **20 fresh rendered frames per wall-clock
second**, targeting **24 fps live capture** without speeding up a slow simulation.
These numbers are not model-invocation rates or fulfilled requirements. Simulation
real-time factor, inference cadence, input-to-actuation age, observation age and
capture continuity need separate evidence. Phase 5 fixes the share of the
driving system: input resolution, measurement window, drop tolerance, freshness
limits and control deadlines. The simulator's frame rate, capture rate and
render resolution are fixed with the System 2 bench before the readiness probe.
The CARLA map and route are also fixed with the System 2 bench before the
readiness probe.

The released checkpoint must be evaluated with its compatible geometry and
history. Fast synthetic-input results do not prove its performance. Neither
interface compatibility nor recorded-input inference proves useful closed-loop
driving on CARLA imagery. Invalid, lost or stale plans require a defined
stop/disable response in simulation and retained failure-path evidence.

## Concerns (Phase 1)

Each in-scope item leads to the questions it raises; three items raise two
questions each, with different stakeholders (owner decisions of 2026-11-02).
A question is held by the party it serves, not only by the roles that check
the answer. The vehicle occupants state what they expect of the vehicle. Each
concern uses the SAF type that matches the question. The viewpoint of each
view frames the concerns it addresses. The needs table states the timing
and reproducibility needs. The assurance view shows which records could
support a claim and which assumptions and gaps limit it.

- **Learned driving:** `drivenAlongTheRouteConcern`, the vehicle occupants are
  taken along the route the driver chose, by the driving system's own plans.
  Operational capability; vehicle occupant. Answered by the Phase 2 story.
- **Learned driving:** `checkpointCommandAuthorityConcern`, the checkpoint's
  plan determines the commands with nothing in between. Physical functional
  mapping; systems engineer, verification engineer, reviewer.
- **Integration and observation:** `scoreCommandPathConcern`, plan and command
  items pass through S-CORE, not beside it. Physical internal exchange; system
  architect, software developer, maintainer.
- **Integration and observation:** `aaosObservationFidelityConcern`, AAOS shows
  the live plan, state and health to the driver, who is a vehicle occupant.
  Physical context exchange, because Phase 2 keeps AAOS SDV in the context;
  vehicle occupant, verification engineer, reviewer.
- **Feedback and timing:** `degradedInputBehaviorConcern`, a defined response
  to invalid, lost or stale camera input, ego state, route or plan. Functional
  behavior; vehicle occupants, road users, safety expert, system architect.
- **Feedback and timing:** `timeDomainHonestyConcern`, every timing claim names
  its time domain. Argumentation assurance; verification engineer, systems
  engineer.
- **Closed-loop evidence:** `reproducibleClosedLoopEvidenceConcern`, rerunnable
  scenarios, per-hop logs and the actual capture. Argumentation assurance;
  verification engineer, maintainer, reviewer.

The Phase 1 gates check that each concern has native stakeholders and a
frame, and that one concern is not the boundary concern. They do not judge
whether the stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context (Phase 2)

AAOS SDV is a **context role**, not part of the driving system (owner decision
of 2026-11-02). Remove it and the plan-to-command chain is unchanged; only the
observation is lost. Putting it inside would make the display's correctness and
delay something the system delivers, which Phase 0 does not claim.

- **Inside the system of interest:** camera and ego-motion input, learned
  planning, command execution and operational-state publication, as Phase 0
  draws it. The plan and the commands cross S-CORE inside it. The publication
  ends at its receiving end in the AAOS SDV guest, as in INC-MW-011.
- **Around it, System 1 roles only:** these roles are the vehicle the system
  drives, the road environment its cameras see, and navigation. They also
  include the driver, who chooses the destination and watches the state, and
  the AAOS SDV guest. That guest is part of the existing S-CORE and AAOS SDV
  integration, with the application that presents the published state. CARLA,
  the cloud bench and the capture instruments realize the vehicle, the scene
  and the route for verification. They are System 2 and stay out of the
  context.
- **Exchanges:** the vehicle provides camera images and ego motion, and
  navigation provides the route. The driving system sends steering and
  acceleration commands to the vehicle. It sends the plan, vehicle state and
  health to AAOS SDV. Nothing flows from AAOS SDV back into the loop.
- **Navigation** is an operational role, not a platform (owner decision of
  2026-11-02). It holds the road map and gives the route to the destination
  the driver chose. Which computer runs it is a Phase 8 allocation. If a later
  phase allocates it to the AAOS SDV guest, AAOS SDV becomes an input to the
  loop and the context-role decision reopens.

Three words stay apart:

- **route:** where the vehicle is to go, from navigation: the destination,
  the route to it and the map of the roads around the vehicle;
- **plan:** how the vehicle moves through the next seconds, the trajectory
  the checkpoint computes along the route;
- **command:** the steering and acceleration that carry the plan out.

The story has four scenarios:

- **`SC-DRIVING-001`:** the checkpoint plans along the route from navigation,
  its plans move the vehicle, and its motion changes the next images.
- **`SC-DRIVING-002`:** AAOS SDV shows the live plan, vehicle state and health
  of this run, outside the control loop.
- **`SC-DRIVING-003`:** invalid, lost or stale camera images, motion, route
  or plan leads to the defined stop or disable response.
- **`SC-DRIVING-004`:** with AAOS SDV down or late, the loop goes on unchanged
  and no stale state is shown as live.

The response and its deadlines, and how a stale observation is marked, are
fixed with the requirements in Phase 5. The Phase 2 gates check one context
holding the system of interest and a story bound to it and to the context
parts. Review judges the roles and the scenarios.

## Capability classification (Phase 3)

The [ADAS/AD classification view](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingclassificationview)
shows one candidate: `autoE2EDrivingStack`. In the
[SysML classification](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_capability_classification.sysml),
follow its two dependencies to
`drivingStackVariability` in the governed scope and `gapProductLineAdmission`
in the framing.

AutoE2E needs cameras, ego-motion history and Linux. It takes no LiDAR input.
The feature model leaves LiDAR selectable and derives the adapter for
AutoE2E and Eclipse S-CORE.

The AutoE2E reference configuration is valid but not admitted. It realizes
S-CORE Integrated, which ADR 0023 added for Autoware. That does not admit a
different driving application. The scope still defers that choice and
requires Autoware and LiDAR. The proposal on the admission gap keeps
Vehicle-Target AEBS and the independent emergency command path common.
It does not establish how the candidate provides them.

The Phase 3 gate checks only that each recorded characteristic is a feature
candidate or deferred scope; review judges the classification.

## Stakeholder needs (Phase 4)

Seven needs, `NEED-DRIVING-001` to `NEED-DRIVING-007`, take the candidate
driving system as subject. Each need is held by the parties it serves, not by
the roles that check the answer. Each derives from one non-boundary Phase 1
concern, which its source names:

- **Driven along the route:** the driving system's own plans move the vehicle
  along the route the driver chose (001; vehicle occupants).
- **S-CORE command path:** plans and commands pass through S-CORE (002; system
  architects, software developers, maintainers).
- **AAOS observation fidelity:** the loop publishes its live state with
  producer and time (003; vehicle occupants, verification engineers). It also
  runs unchanged when AAOS SDV is down or late (004; vehicle occupants).
- **Degraded input behavior:** a defined stop or disable response to degraded
  camera images, motion, route or plans (005; vehicle occupants, road users).
- **Time-domain honesty:** inputs, plans and commands carry their times (006;
  verification engineers, systems engineers).
- **Reproducible evidence:** each run identifies its checkpoint and
  configuration (007; verification engineers, maintainers, open-source
  reviewers).

The form of the inputs the pinned checkpoint takes is no need of its own;
Phase 5 states it as requirements derived from `NEED-DRIVING-001`.

The no-autopilot, replay or overlay condition is likewise not part of what an
occupant states. The planned review `SC-DRIVING-005` checks it, and it is a
success criterion of `REQ-DRIVING-011`.

Each need has its own planned stakeholder review, `SC-DRIVING-005` to
`SC-DRIVING-011`, watching a Phase 2 scenario. Phase 5 fixes the limits and
the deadlines. No need covers driving quality: the original charter scopes checkpoint
authority, and poor driving is a hold or redirect condition of the performance
gap. The Phase 4 gates check that each need has a statement, a stakeholder, a
source, a rationale and a planned review. Review judges whether the needs are
the right ones.

## Requirements (Phase 5)

Thirty-five requirements, `REQ-DRIVING-001` to `REQ-DRIVING-035`, take the
candidate driving system as subject. Each derives from one need through
`DerivesFromNeed` and carries one verification method, `test`, and its success
criteria; each statement carries one obligation. The terms the statements use,
among them run, step, motion sample, plan, valid plan, health and stop response,
are defined once in the needs-and-requirements model. A value taken from the
AutoE2E source cites that source at the checkpoint pin. Phase 5 sets the
freshness limits, the deadlines, the stop deceleration and the command limits.
Each limit carries its reason in its rationale.

Two kinds are not functional. The checkpoint, the form of the inputs it takes
and the S-CORE path are design constraints. The increment evaluates them as
they are. A plan therefore comes from that checkpoint through those inputs,
and the commands computed from it travel over S-CORE. The limits on planning
time and on independence from observation are performance requirements. Neither
kind is functional, so only the other 23 requirements must be allocated to a
function in Phase 6. Grouped by the need they answer:

- **Driven along the route (001):**
  - One plan for each 100 ms step of simulation time, with no two consecutive
    steps without one (001).
  - Each plan by inference of the pinned checkpoint on the camera images,
    ego-motion history and route of its step (002).
  - Input form: six camera images at the two sizes the checkpoint asks for
    (003) and seven earlier images per camera (004).
  - One projection operator per image (005), the `map_context` raster (006)
    and the `route_mask` raster (007).
  - 64 motion samples 100 ms apart before the step, worked out from the
    vehicle's positions, with yaw rate and curvature given as zero (008).
  - Standstill until both histories are complete (009).
  - Histories only from images and samples captured in the run (010).
  - Commands only from the newest valid plan and current motion (011), within
    the steering and acceleration limits the configuration names (012).
  - Each plan within 100 ms of wall-clock time after its newest camera image
    (013), kept on this need by owner decision.
- **S-CORE command path (002):** plans and the commands computed from them reach
  the actuation only over Eclipse S-CORE (014).
- **AAOS observation fidelity (003, 004):**
  - Each plan and each motion sample is published once, with its producer and
    time, within 100 ms of wall-clock time (015, 016).
  - Health is published at least every 200 ms of wall-clock time, including
    while no plan is produced (017).
  - With the same recorded inputs, AAOS SDV can receive on time, 1 s late or
    not at all (018, 019).
  - In each case, plans and commands differ no more than two reference runs
    with AAOS SDV receiving on time differ (018).
  - In each case, planning time stays within 10 ms of its value with AAOS SDV
    on time (019).
- **Degraded input behavior (005):**
  - One stop response decelerates at 4 m/s² to standstill (020) and holds the
    steering command (021).
  - It then keeps the vehicle at standstill to the end of the run (022).
  - If a camera's images are missing, invalid or more than 200 ms of
    simulation time old, the stop response begins (023).
  - If the newest motion sample is invalid or more than 200 ms old, the stop
    response begins (024).
  - If the route is more than 1 s old or holds no corridor, the stop response
    begins (025).
  - If the newest valid plan is more than 300 ms old, the stop response begins
    (026).
  - If a plan is not 64 finite pairs, the stop response begins (027).
  - If no valid command has reached the actuation for 200 ms, the stop
    response begins (028).
  - The stop and its cause are published within 100 ms of wall-clock time
    (029).
- **Time-domain honesty (006):**
  - Each camera image and motion sample carries its capture time in simulation
    time (030).
  - Each plan carries the capture time of its newest image and its production
    time on the host clock (031).
  - Each command carries its plan, its issue time on the host clock and its
    actuation time in simulation time (032).
- **Reproducible evidence (007):**
  - Before its first plan, each run records its checkpoint SHA-256, its source
    revision and its configuration SHA-256 (033).
  - Every plan names that record (034).
  - A checkpoint that differs from the named SHA-256, or a configuration that
    names none, yields no plan (035).

Two time domains stay apart. What the vehicle lives through is counted in
simulation time. That includes input age at the command, the interval between
plans, and the freshness limits and deadlines of the stop response. What the
host does is on its monotonic clock: planning time, publication time and the
S-CORE transport delay. No rate or age is read in a domain it was not measured
in.

The simulator's rendered frame rate, capture rate and render resolution stay
open with the System 2 bench. The CARLA map and route of `SC-DRIVING-001` also
stay open there. The model records these items on `gapClosedLoopPerformance`.

The requirements are not core. The driving system enters a member product only
with the driving stack recorded in Phase 3 as the feature candidate
`autoE2EDrivingStack`. Phase 9 adds that feature to the feature model and links
the system of interest to it. No member product, safety, on-road or production
claim is made. The Phase 5 gates check that each requirement has a statement,
derives from a need, and has one subject and one verification method. As
advisories, they check that its subject is the system of interest and that it
states its success criteria. Review judges whether the requirements are the
right ones and whether their values hold.

## Functional architecture (Phase 6)

Seven functions break the driving system down, in the order of one step:

- **`identifyRun`** compares the checkpoint file's SHA-256 with the SHA-256
  named in the configuration. It refuses to plan from any other checkpoint and
  records the run identity before the first plan;
- **`assembleInputs`** marks each camera image and motion sample with its
  capture time and builds the inputs the checkpoint takes, from inputs
  captured in the run;
- **`planTrajectory`** makes the plan of a step by checkpoint inference and
  marks it;
- **`superviseLoop`** detects degraded camera images, motion, route and plans,
  and sets the mode;
- **`commandVehicle`** computes the steering and acceleration commands of each
  mode;
- **`applyCommands`** gives the commands to the actuation of the vehicle,
  marks their actuation time and reports its actuation state;
- **`publishState`** publishes the plans, the vehicle state, the health and a
  stop for observation.

They are leaf actions of the functional flow
`ClosedLoopDrivingFunctionalFlow`. The flow takes the camera images, ego-motion
state, and route of Phase 2 in. It sends commands to actuation and operational
state to the state observer. Inside, the functions exchange checkpoint inputs,
input condition, plan, mode, and run record. Since the 2026-11-06 amendment,
they also exchange actuation state: what actuation applied and when, or whether
its stop holds and why. That item flows only from `applyCommands` to
`publishState`. This publishes actuation stops (REQ-DRIVING-028) with their
cause (REQ-DRIVING-029), matching supervision stops. Before the amendment, the
publisher saw only the supervision mode. Phase 8 found the hole as
GAP-DRIVING-005, so the owner amended the model instead of narrowing
REQ-DRIVING-029.

The boundary items state what sensing gives the system, without a vehicle
signal specification. A `CameraImageInput` carries one image per position for
the six positions of `CameraPosition`, in the order REQ-DRIVING-003 fixes. Each
image carries its capture time in simulation time, its size in pixels and its
camera's calibration. The system builds the projection operator of
REQ-DRIVING-005 from that calibration. An `EgoMotionInput` holds the samples of
the vehicle's motion, each an `EgoMotionSample`. Each sample carries the
vehicle's position and heading in the frame of the route's map, as ISQ
quantities. It also carries speed, longitudinal and lateral acceleration and
yaw rate, as ISQ quantities, with its sample time. From the positions, the
system works out the checkpoint's history the source's way (REQ-DRIVING-008).
Also, at the position and heading of a step the two rasters of the route and
its map are drawn (REQ-DRIVING-006, REQ-DRIVING-007). The checkpoint gets the
history's yaw rate and curvature as zero (REQ-DRIVING-008). This is the bounded
deviation of the owner's decision of 2026-11-09 that GAP-DRIVING-010 records.
Fed back in the closed loop, the checkpoint's own yaw history turned its plans
off the lane.

GAP-DRIVING-011 records a separate limit, accepted on the owner's decision of
2026-11-10: the pinned checkpoint takes no turn from the route. This holds when
comparing a hard-left route with its hard-right mirror under the same camera
images, map and motion history. That swap changes the planned heading at 6.4 s
by at most 0.02 degrees. A turn at a junction needs about 60 degrees. That
holds with the REQ-DRIVING-008 history, with the recorded history and with a
road-wide route corridor. It also holds with a destination marker 40 m along
the route, and with the cameras blanked and no map. Therefore, the scenario's
route needs no branch choice, and every junction on it is passed straight on.
Along that route, CARLA's route planner gives only lane-follow and straight
road options. Keep it so when you change the route; the evidence claims no
route following at junctions. The gap closes only with a checkpoint whose plans
take the turn from the route, and the model revisits it when upstream publishes
one.

GAP-DRIVING-012 records a third limit, accepted on the owner's decision of
2026-11-10: the pinned checkpoint does not keep the vehicle in its lane. Two
bench errors made the first straight-route runs drift faster than the plans
asked, and both were corrected that day. First, the actuation adapter applied
every steering command at twice its angle. It scaled the steer by the 35 degree
command limit instead of the vehicle's 70 degree maximum. Second, the command
law asked for 0.6 degrees more steering to the left than the plan did. In the
three runs after both corrections the vehicle stayed within 0.16 m of the route
for 10 s. Then its heading turned 2.3 to 2.4 degrees to the right between 15 s
and 30 s. In two runs, it crossed the lane marking on its right after 31.5 s
and 35.1 s. In the third, a turn of 1.6 degrees that no command asked for had
put it 1.4 m to the left by then. With the vehicle more than 0.3 m to the right
of the route, none of 269 plans pointed back. With the vehicle more than 0.3 m
to the left, only 25 of 165 did. With the yaw history from REQ-DRIVING-008, the
plans do not correct a drift. With the checkpoint's own yaw history, they turn
off the lane within seconds (GAP-DRIVING-010), so no setting keeps the lane.
The review of NEED-DRIVING-001 (SC-DRIVING-005) names both limits, and the
evidence claims neither lane keeping nor driving along the route. The gap
closes only with a checkpoint that keeps its lane in a closed loop.

Three decisions shape the functional architecture:

- **One command path.** The stop response is a mode of `commandVehicle`, not a
  second source of commands, and only its commands reach the actuation. When
  commands stop arriving there, `applyCommands` applies the stop response
  itself (`REQ-DRIVING-028`).
- **Observation one way.** Nothing `publishState` gives flows back into the
  loop, and it never waits for a receiver. The two requirements on
  independence from observation (018, 019) are allocated to it.
- **Modes.** The health names three modes: priming, driving and stopped.
  `ClosedLoopDrivingModes` holds them. Stopped has no transition out, so a
  stopped run stays stopped until it ends.

Every requirement except one is allocated (`allocatedTo`) to the functions that
carry it. That includes the 23 functional requirements the gate asks for.
Design constraints and performance limits also allocate to the functions they
bind, such as input form to `assembleInputs` and planning time to
`planTrajectory`. `REQ-DRIVING-014` constrains the path from planning to
actuation, not a single function. In Phase 8, `VehicleCommandActivity`
publishes the command to the actuation adapter over S-CORE `mw::com`. A
dependency links that publisher to `REQ-DRIVING-014`. Neither the dependency
nor a function allocation claims satisfaction.

Two views of the SAF System Functional Breakdown Structure viewpoint publish
the architecture:

- the breakdown view `closedLoopDrivingFunctionBreakdownView`, which lists the
  items and the seven functions of the flow but draws no item flows; they are
  in the model;
- the matrix `closedLoopDrivingRequirementFunctionMappingView`, with the
  requirements in rows and the functions in columns.

The matrix also answers the Phase 1 concern `degradedInputBehaviorConcern`. It
shows `superviseLoop` detecting degraded inputs and plans, `commandVehicle`
stopping the vehicle, and `applyCommands` stopping it when commands stop
arriving. The Phase 6 gates check that a function exists and that each
functional requirement is allocated to a function. As advisories, they check
that the architecture carries each requirement and that each function carries a
requirement. Review judges whether these are the right functions.

### The loop, the modes and the interfaces

Three more parts of the model answer the rest of what Phase 6 asks: the flows,
the states and the interfaces.

- **The system process.** `ClosedLoopDrivingSystemProcess` is one cycle of the
  loop. Its participants are the parts of the Phase 2 operational context
  (`closedLoopDrivingOperationalContext`) and its system of interest. They bind
  by reference, as the story's actors do. The process declares no part of its
  own, so the increment has one context. Each participant owns and performs its
  functions of the loop, as the swim lane of its function. Navigation gives the
  route, and the vehicle's cameras and motion sensing give the images and ego
  motion. The vehicle's actuation applies the commands, and the state observer
  presents the published state. Those five are functions of the context elements
  (`ContextElementFunction`), outside the scope of the driving system: no
  requirement is allocated to them. The driving system performs one functional
  flow usage, the same one its functional boundary performs, as one action of
  the process. The five items that cross its boundary are the flows of the
  process. Each flow chains through the participant that gives it and the one
  that takes it. Nothing flows back from observation.
- **The modes.** Each mode of `ClosedLoopDrivingModes` states what
  mode-dependent functions do in that mode. A dependency runs from each such
  function to each mode it depends on: `commandVehicle` to all three, and
  `publishState` to stopped.
- **The interfaces.** `ClosedLoopDrivingFunctionalBoundary` represents the
  driving system at its functional boundary. It specializes
  `ClosedLoopDrivingSystem` and carries five port definitions: three in and two
  out, with one directed item each. Each item specializes its Phase 2 item. The
  ports name no computer, transport or technology, and no item is typed with a
  vehicle signal specification. That typing starts in Phase 8, at the port where
  an item enters a software contract.

The parties they serve hold three concerns of this phase. System architects and
systems engineers hold the process concern. System architects and software
developers hold the modes concern, and systems engineers and software
developers hold the interfaces concern. One view answers each concern. The
process appears as an action flow of the SAF System Process viewpoint. The
modes appear as a table of the System State viewpoint, which also frames
`degradedInputBehaviorConcern`. The five port definitions and their items
appear as a tree of the System Interface Definition viewpoint. SysIDE draws no
definition in an interconnection view. The requirement matrix uses the System
Requirement Traceability viewpoint, which shows which function a requirement
addresses. With the breakdown tree and that matrix, Phase 6 publishes five
views in the shared ADAS/AD index.

## Logical architecture (Phase 7)

`closed_loop_driving_logical_architecture.sysml` answers what
technology-independent logical elements realize the seven functions. The
decomposition subject is the system of interest itself.
`ClosedLoopDrivingLogicalSystem` specializes the Phase 6 functional boundary,
keeps its five ports and owns the system's inside one level below the boundary.
The context elements of Phase 2 stay outside and undivided. The local views
and the standalone assignment use `closedLoopDrivingLogicalSystem`. It depicts
the context's `drivingSystem`, not a second system.

The owner decided on six logical elements rather than one per function
(2026-11-06). Functions share an element when nothing requires them to be
separately placeable. They split where a requirement constrains the exchange
between them or demands that one keeps working when the other does not.

- **Input conditioner** carries the assembly of the checkpoint inputs: the
  ingress of the system.
- **Planner** carries run identification and trajectory planning. Because the
  identity check inspects the checkpoint the planner loads, the two functions
  share this element.
- **Loop supervisor** carries the supervision of the loop and is the one
  authority on the mode; it issues no command.
- **Vehicle commander** carries the commanding of the vehicle, the one command
  source, with the stop response as a mode of its computation.
- **Actuation gateway** applies commands at the actuation. If no valid command
  reaches it, it applies the stop response itself (REQ-DRIVING-028). Therefore,
  it stays separate from the commander. It reports its actuation state to the
  state publisher, off the loop.
- **State publisher** carries the publication of the operational state, one
  way; nothing it provides flows back into the loop. It publishes the stop
  with its cause whether the supervisor or the actuation gateway decided it.

`ClosedLoopDrivingResponsibility` maps the seven functions to the six
logical elements. Each nested allocation starts at the function that carries
the Phase 6 requirement. The standalone system and the vehicle use the same
assignments. They do not establish realization, deployment or runtime results.
A lost command and a stalled producer are different failures. The
[functional flow](../../textual-notation-of-model/packages/shared-assets/adas-ad/closed_loop_driving_functional_architecture.sysml)
orders `applyCommands` after `commandVehicle` and passes it the command.
That order gives no independent start when the producer stalls.
The [simulation adapter](../../implementation/closed-loop-driving-bench/actuation-adapter/README.md)
checks on world ticks while a command is in force. It starts the timeout stop
when the elapsed time since the last actuation exceeds 200 ms. That check
needs advancing ticks and does not cover silence before the first command.

REQ-DRIVING-028 specifies 200 ms of silence. Its communication-loss test
allows up to 300 ms after the last arrival. VC-DRIVING-028 remains unexecuted.
Neither the test design nor the adapter establishes a vehicle guarantee.
Before admission, the vehicle team must resolve independent activation and
timing for both failures under GAP-VEHICLE-001.

The exchanges are connections between typed ports:

- Inherited ports delegate boundary items inside; ego motion goes to the input
  conditioner, the vehicle commander and the state publisher.
- Inside, the checkpoint inputs and the input condition leave the input
  conditioner.
- The planner sends the plan to the loop supervisor and to the state publisher.
- The loop supervisor sends the newest valid plan and the mode to the vehicle
  commander, and sends the mode to the state publisher.
- The vehicle commander sends the command to the actuation gateway.
- The actuation gateway sends the actuation state to the state publisher (the
  amendment of 2026-11-06 for GAP-DRIVING-005).

The plan and command exchanges are the ones REQ-DRIVING-014 constrains, the
actuation state the one REQ-DRIVING-029 times, and Phase 8 places them on a
technology. No element, port or exchange names a computer, a process, a
transport or a signal catalogue.

The parties they serve hold three concerns of this phase. System architects and
software developers hold the structure concern. System architects and
verification engineers hold the function mapping concern. Systems engineers and
software developers hold the internal exchanges concern. One view answers each
concern, following the method's list of views per phase. The structure appears
as a tree of the SAF System Structure Definition viewpoint. The mapping appears
as a function-by-logical-element matrix of the System Function Mapping
viewpoint. The exchanges appear as an interconnection of the System Internal
Exchange viewpoint. The [ADAS/AD index](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivinglogicalstructureview)
lists the three views.

## Physical and software realization (Phase 8)

`closed_loop_driving_physical_software_realization.sysml` answers what
software, hardware and deployment elements realize the six logical elements,
and on which technology the exchanges travel that REQ-DRIVING-014 and
REQ-DRIVING-028 constrain. The owner's picks of 2026-11-06, as amended on
2026-11-09 from the readiness probes (below):

- **Topology A, one FEO agent.** The loop runs as one Eclipse S-CORE program:
  a fixed-execution-order agent (eclipse-score/feo v1.0.5 with a DE4SDV
  **event trigger**). Once per camera frame, that agent runs four activities in
  one Linux process, in loop order. Those activities condition the inputs,
  infer the plan, supervise the loop and command the vehicle. The trigger takes
  the newest frame and counts the frames it skipped. Each activity is a
  software element that carries one logical element: a Rust shell over C++
  libraries, because FEO's topics are Rust-only. The **actuation adapter** and
  the **state publisher** are separate S-CORE applications. As a result, the
  REQ-DRIVING-028 stop response survives the agent, and observation stays off
  the loop. The two S-CORE SOME/IP gateway processes, `gatewayd` and `someipd`,
  carry the publisher's reach to the guests. The Launch Manager of S-CORE
  Lifecycle runs as root. It starts and supervises the three programs and
  carries no logical element.
- **The planner on PyTorch in the agent's process.** The plan inference
  activity runs the pinned AutoE2E checkpoint on PyTorch, with DE4SDV's
  rounding-level kernel changes and pinned libraries (torch 2.7.1, triton
  3.3.1, cuDNN 9.26.0.51). The pick of 2026-11-06, an inference engine over
  an ONNX export, failed at the export: the exporter ran out of 64 GB of
  memory. The stack's parity with the reference stays an assumption
  (ASM-DRIVING-002) with GAP-DRIVING-003 behind it. No recorded run of phase
  10 gave the parity case VC-DRIVING-002 a pass or a fail.
- **S-CORE at v0.10.0** (reference_integration `ca2a5f03`): Communication
  v0.6.0, Lifecycle v0.10.0, Logging v0.2.6, Time v0.3.1, Configuration
  Management v0.3.1. FEO (GAP-DRIVING-001, built beside them with eight
  module overrides) and the SOME/IP gateway of INC-MW-011 sit outside that
  baseline and are pinned separately. No source is vendored. **KUKSA stays
  unselected** (ALT-MW-KUKSA-001).
- **Simulator at wall-clock pace, never waiting for a plan.** The simulator
  runs in synchronous mode with a 100 ms step. A world-side pacer ticks it on
  the wall clock, so no element of the loop ticks it. Capture times come from
  the frame index. Simulation time comes with each measurement and from the
  world snapshot at the actuation adapter; wall-clock time from the host. The
  simulator server and the scenario's route provider are System 2 context
  realizations. The route provider realizes Phase 2 navigation on the S-CORE
  host rather than on the AAOS guest. Therefore, the context-role decision of
  2026-11-02 stays closed. The loop uses the simulator's sensors: a simulated
  sensor rig inside the server. That rig holds six cameras at the
  `CameraPosition` positions and one ego-motion source. Its geometry is the rig
  profile of the pinned checkpoint's dataset at the source pin. One JSON per
  dataset rig gives the dataset's curvature rule and six cameras' native image
  size, intrinsic matrix and camera-to-reference pose. Which profile applies
  follows the checkpoint pinned in Phase 10, so the model states the rule and
  no number. The ego motion is the simulator's vehicle state, which is ground
  truth without a sensor's noise and latency (ASM-DRIVING-004). The projection
  operators are built from the simulated cameras' calibration, with the
  profile's principal-point offset recorded at the pin. The product line's
  sensing boundary types its camera as a detection camera, so it does not type
  these cameras. The rig has separate dependencies on the motion and
  perception sensor groups. It does not represent the perception pipeline.
- **The production observation path, typed.** The publisher receives the plan,
  mode and ego-motion sample from the agent, and the actuation state from the
  actuation adapter. Each arrives as an mw::com event, with
  `MAP-DRIVING-ACTUATION-STATE` for the actuation state. The operational state
  leaves the publisher as an mw::com event and passes through `gatewayd` and
  `someipd`. It crosses a VXLAN segment on SOME/IP into the SDV Core VM. There
  it becomes a typed Data Tunnel topic (a VSIDL message, GAP-DRIVING-006). It
  then reaches the observer on the IVI VM through the SDV Gateway. Nothing
  flows back.
- **VSS at the contract ports.** COVESA VSS types the ego-motion sample where
  it enters the S-CORE contract. The commanded acceleration and steering angle
  are two `DE4SDV_VSS_Extensions` candidates, local to DE4SDV.
- **Three hosts** (2026-11-09). The S-CORE host carries the driving software
  and route provider on the planner's GPU. That RTX PRO 6000 class card runs
  nothing else. The simulator host renders on its own GPU, and the guest host
  runs the two AAOS SDV guests under KVM. The simulator's exchanges cross the
  bench network; a VXLAN segment joins the S-CORE host to the guests' bridge,
  so the guest images stay unchanged. The cloud's GPU hosts nest no VM, and the
  planner missed its budget whenever the simulator rendered on its card.
- **Bench rules and recording** (2026-11-09). Eight operating rules govern the
  bench. They require pinned planner code, a parity check at start,
  capture-safe preprocessing and no recompilation after warm-up. They also
  require a 64-entry history cache, capture times from the frame index and
  keeping the simulator off the planner's card. Finally, every judged or
  recorded run needs one **warm-up lap** with every camera first. Each host
  records its part of a run in real time. The simulator's **NVENC** encoder
  encodes its chase view. The guest records the IVI screen, and the terminals
  are recorded as terminal sessions. Nothing is retimed.

Each logical element is allocated to the software element that carries it.
There are eight allocations, because the publisher reaches the observer through
three elements. Each crossing of an item into a software contract has a
system-to-software signal mapping with its record (`MAP-DRIVING-*`, nine
candidates). Each record states what the item is, which contract it enters, its
type and unit, its timing and its transformation. It also names where the bench
keeps the contract that Phase 10 authored, and what is left to do. An
allocation is a responsibility assignment, no deployment or runtime claim; a
mapping is no interoperability claim; a pin is no build claim.

Four assumptions and eight gaps record what the realization depends on and
what it found. Four of the gaps, GAP-DRIVING-010 to GAP-DRIVING-013, are
accepted as known limits (see Phase 6 and the readiness probes below); the
others are deferred. The **readiness probes** of 2026-11-07 to 2026-11-09
retired two gaps. For GAP-DRIVING-002, the SOME/IP gateway built against the
v0.10.0 modules and carried 600 of 600 events between two hosts to the IVI VM.
For GAP-DRIVING-004, the simulator's client library linked into an S-CORE
application. They narrowed GAP-DRIVING-003 to the planning stack's parity and
turned GAP-DRIVING-007 into the open question of the three hosts in one run. A
probe is evidence for an amendment, never a result of the increment. With the
simulator on its own card the planner met REQ-DRIVING-013's budget at
wall-clock pace in the probe, so the increment needed no redirect. The first
verification runs missed it narrowly: **GAP-DRIVING-013**, accepted on the
owner's decision of 2026-11-10, records the margin. In three runs on the
straight route 97.5 to 99.2 % of the plans came in time. In each run, two in a
row missed, the latest by 7.7 ms. An earlier run met the budget at its 99.0 %
limit, with the vehicle standing for most of the window. After the agent began
drawing a step's navigation raster ahead of the step, the two complete
closed-loop runs met it. Both had all 600 plans in time, with the latest after
96.5 and 98.3 ms. The checkpoint's inference alone takes about 90 ms of the
100, so a few milliseconds anywhere make a miss. The limit stays at 100 ms.
**GAP-DRIVING-005** emerged from the placement. The actuation adapter's own
stop response (REQ-DRIVING-028) had no path to the publication REQ-DRIVING-029
asks for. Phases 6 and 7 had no flow from the actuation gateway to the
publisher. On 2026-11-06, the owner decided to amend phases 6 and 7 with an
actuation-state flow to the publisher. The amendment landed in phases 6 to 8,
and the gap record left the model. It added the `ActuationState` item and flow,
the `actuationStateToPublisher` connection and the
`actuationStateOverSCORECommunication` hop with `MAP-DRIVING-ACTUATION-STATE`.
The same amendment described the sensing in its proper places. It covered the
Phase 6 exchange types and the Phase 8 simulated sensor rig with
ASM-DRIVING-004. It also covered the dependency on the product line's sensing
assembly. The sensors stay the vehicle's, context of the loop: the logical
architecture decomposes the system of interest only. The reading of plan hops
inside the agent, using FEO topics rather than the Communication module, was
settled the same day. Because they are not hops between processes,
REQ-DRIVING-014 does not constrain them. The comment
`reqPlansAndCommandsOverSCOREReading` holds this reading. The other gaps are
readiness-probe items that run before phase 10 builds anything. They cover FEO
and the gateway against v0.10.0, model export and parity, and the simulator
client's build. They also cover the typed topic and a GPU and KVM host. A paid
host needs the owner's campaign authorization.

The owner decided on 2026-11-06 what the IVI observer presents, and the
observer part records it. It presents the operational state and nothing else.
That includes the plan with its producer, production time and run record, plus
the vehicle state sample with its sample time. It also includes health, the
mode with any stop cause, and the run identity. It shows no camera images, no
commands and no route, and sends nothing back. Its screen shows two clocks side
by side: the simulation time of the newest input and the wall-clock time of the
publication. This prevents any reading from mixing the time domains. The
screen's recording is phase 10 evidence.

Four views answer the phase's questions:

- The structure appears as a tree of the SAF Physical Structure Definition
  viewpoint.
- The logical-to-software mapping appears as a matrix of the Physical Logical
  Mapping viewpoint.
- The S-CORE path appears as an interconnection of the software realization in
  the Physical Internal Exchange viewpoint. It frames the Phase 1 concerns for
  the S-CORE path and the checkpoint's command authority.
- Bench boundary crossings appear as an interconnection of the physical system
  in the Physical Context Exchange viewpoint. That view frames the Phase 1
  observation-fidelity and command-authority concerns, with each exchange shown
  as a flow labelled with its item. Into the simulator server flows the vehicle
  control and nothing else; out of it flow the camera stream, ego motion and
  simulation clock. The route comes from the route provider. The operational
  state flows on SOME/IP into the SDV Core VM and on the Data Tunnel topic to
  the IVI VM.

The last viewpoint is not yet in the method's views-per-phase list for Phase 8.
`tests/test_views_per_phase.py` pins that deviation, and a method change
proposes the entry. The [ADAS/AD index](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#closedloopdrivingphysicalstructureview)
lists the four views.

## Variability and configuration (Phase 9)

`closed_loop_driving_variability_configuration.sysml` answers which product
of the line the driving system belongs to, and with which selections. The
owner's picks of 2026-11-06, after the phase 3 decision of 2026-11-02 that
the driving stack is a feature and requires the camera:

- **The feature.** `autoE2E` joins the feature model's vehicle-application
  group (`F-PLATFORM-VEHICLE-APPLICATION-AUTOE2E`) and corresponds to the
  driving-stack variability the governed scope defers. It adds two requires
  constraints: C012 on the camera and C013 on Linux (the mirror of C011 for
  Autoware). Its middleware pairing follows the pattern used by openpilot and
  Apollo. It excludes `androidSDV`, `autosarAdaptive` and `noMiddleware`,
  because no derivation rule exists for those pairs. One derivation rule covers
  the pair with Eclipse S-CORE and derives the adapter `autoE2EToSCORE`. An
  exclusion lifts the day someone adds an adapter and its rule; a
  `requires eclipseSCORE` would have frozen the bench architecture into the
  line. The exclusion of `androidSDV` costs the driving member nothing.
  `middleware` is the main-side integration middleware, one per product. The
  member's AAOS SDV is the guest middleware of the guest side.
- **The shared asset.** `sdv_platform_stack.sysml` gains the two variants
  the binding and the rule target: `autoE2E : AutoE2EStack` and
  `autoE2EToSCORE : AutoE2EToSCOREAdapter`. The adapter is the mw::com
  binding code of the three programs of Phase 8, no program of its own.
- **Which requirements apply.** The feature model binds `candidateDrivingSystem`
  to `autoE2E`. The 35 requirements follow that subject. REQ-DRIVING-014
  also requires `eclipseSCORE`. The software realization follows the derived
  adapter `autoE2EToSCORE`. Each verification case follows the requirement
  it verifies. Selection does not mean that a case has run.
- **The configuration.** `closedLoopDrivingAutoE2ESCOREReference` selects
  AutoE2E, Eclipse S-CORE, Linux and KVM on the main side. It selects Android
  with the AAOS SDV middleware in the guest, the camera alone, and the HMI
  display. The observer of the IVI VM is this member's display, selected on the
  same ground as MW-CONFIG-002. No shared asset resolves it; the projection
  lists it among the selections SysML does not resolve. No requirement of the
  increment names the display, so, unlike INC-MW-011, no requirement depends
  on `hmiDisplay`. The privileged PLE authority workflow cut the receipt;
  the configurator generated the projection
  `ClosedLoopDrivingAutoE2ESCOREReference` from it. The receipt records the
  configuration as **valid and not admitted**. It realizes the
  S-CORE-integrated alternative, but the driving stack is deferred variability.
  Also, the configuration does not represent the common content (no Autoware,
  no LiDAR). The receipt cut of this phase rebound MW-CONFIG-002's digest, and
  that record did not change. The re-cut of the scope revision of ADR 0023 and
  ADR 0026 changed the records of both configurations and rebound both digests.
- **The configured product.** `DRIVING-CONFIG-001` pairs the projection
  with the Phase 8 realization of the driving system and binds the
  realization's S-CORE services to the selected middleware. Phase 8 composes
  those services in the realization, because the two gateway processes sit on
  the observation path. The binding therefore makes two composers hold one
  instance, whereas INC-MW-011's layer only refers to its services. The product
  states this openly rather than hiding it. The derived adapter and the
  selected application are dependencies, not parts. The adapter is the
  programs' binding code, and the driving agent runs the application's exported
  checkpoint. The product does not compose the physical context. A test keeps
  the host and guest layers of that context typed by the definitions of the
  selected variants. The identity binds the SHA-256 of the receipt, and Phase
  10 evidence binds the identity. The definition specializes no member-product
  type: the member decision that amends ADR 0014 follows the runnable proof, as
  the system's admission gap asks.

Two tree views answer the phase's questions, listed in `VIEWS.md`. One shows
the projection's selections (Product Line Configuration viewpoint). The other
shows the product's assembly with its one binding (Product Model Assembly
viewpoint).

## Verification and evidence (Phase 10)

The shared verification package owns `closedLoopVerificationEnvironment`.
The assurance view links the case performer to this environment and to the
missing run identity. The simulated world and capture hosts are not part of
the driving function.

`closed_loop_driving_verification_evidence.sysml` defines how to check the
requirements. The shared verification system refers to the configured driving
software. It does not own it. The case design follows the decisions of 2026-11-06:

- **One case per requirement.** VC-DRIVING-001 to VC-DRIVING-035, one for
  each of the 35 requirements, every objective binding the requirement's
  subject to the driving software of DRIVING-CONFIG-001 on the bench. Each
  case checks the success criteria its requirement states and adds no
  criterion of its own. Each collects by test and processes and evaluates by
  analysis. That maps the run record to the increment's own outcome vocabulary
  and the standard verdict. In the baseline, every case is Not started and
  every requirement keeps `NotStarted`. Draft verdicts do not change these
  statuses. Cases for one scenario share a run record. For SC-DRIVING-001,
  20 cases read the same run.
- **Verdict mapping.** In `DrivingEvidenceOutcome`, `passBoundedVerification`
  and `passBoundedValidation` both map to `pass`. None of these cases performs validation.
  A missing or partial record gives an inconclusive verdict.
- **One record per run.** `RetainedDrivingRunEvidence` binds
  DRIVING-CONFIG-001, the receipt it ran against, the model revision and the
  scenario. It also binds the checkpoint, source and configuration identities
  from the REQ-DRIVING-033 run record, plus the S-CORE component and simulator
  pins. Finally, it binds the two clock spans kept apart, the retained records
  and the **bench recording**. Since 2026-11-09, the bench recording consists
  of separate real-time recordings, one per host, each with its clocks. They
  cover the simulator's chase view (encoded on the simulator host after a
  warm-up lap), the IVI VM observer display and the terminal sessions. Across
  them, **both clocks** stay visible. A public cut may place them side by side,
  aligned by the run record's clocks, never retimed. This supersedes the single
  capture of 2026-11-06; the public cut of the increment comes from these
  recordings and from nothing else.
- **Claims now, counter-claims from the non-claims.** Seven claims answer one
  phase 1 concern each, and each carries an argument citing the cases that will
  support it. They cover driven along the route, checkpoint command authority,
  the S-CORE command path, observation fidelity, degraded-input behavior,
  time-domain honesty and reproducible evidence. Seven counter-claims keep
  the limits explicit. The exclusion of safety and certification claims
  traces to the engineering use assumption, `asmEngineeringUse`. They
  cover simulated sensors, no real time on target, no safety or certification,
  no membership, checkpoint rights, bounded faults and no verdict yet. A claim
  written before its evidence is a claim to be proven. One tree view of the
  `ArgumentationAssuranceViewpoint` links them, and frames the two phase 1
  concerns of the Architecture Management domain beside the phase's own.
- **The environment's identity stays a gap.** GAP-DRIVING-009 tracks this gap.
  The five readiness probes the owner authorized on 2026-11-06 were read from
  2026-11-07 to 2026-11-09. Phase 8's amendment fixes the hosts, the topology
  and the capture (three hosts, separate recordings per host). The three hosts
  ran together on 2026-11-10 (two closed-loop runs). However, no accepted
  evidence record identifies the hosts, their images and the recording clocks.
  The baseline defers that identity.

## Baseline (Phase 11)

The original framing records
`closedLoopDrivingBaselineDecision` (BL-DRIVING-001-P11) beside the
framing decision. In the shared assets, each of the 15 gap records keeps
its disposition. Moving the boundary does not renew the baseline.

- **Accepted: the integration as built.** The model of phases 0 to 10 and the
  bench under `implementation/closed-loop-driving-bench/`. The framing
  decision asked whether to retain the closed-loop integration; the baseline
  retains it, on drafts and not on evidence of record.
- **No evidence is accepted.** The increment closes without evidence records,
  because the owner ended its runs on 2026-11-11. The recorded runs were made
  on bench branches before the merge, and the merged bench has not run. Every
  case is Not started and every requirement keeps NotStarted. The evaluators'
  verdicts are drafts. Three closed-loop runs followed the corrections of
  GAP-DRIVING-012 and judged 23 cases. Of those 23 cases, 12 pass in all three
  runs. VC-DRIVING-001 fails in two, and six are inconclusive for evidence the
  runs did not record. Twelve cases have no pass and no fail in any recorded
  run. VC-DRIVING-002, -005, -011, -012, -016, -033 and -035 were inconclusive
  wherever judged. No run injected the fault for -014, -024 and -028, and the
  runs for -018 and -019 were not made.
- **Known limits: accepted, still open.** GAP-DRIVING-010 to GAP-DRIVING-013,
  and two framing gaps. `gapClosedLoopPerformance`: nothing measured is
  real-time operation on target hardware, and the simulator's frame rate and
  capture targets have no requirement and no case. `gapModelInputAndFeedback`:
  matching interfaces did not make useful driving, and only the injected
  faults are covered.
- **Deferred to a later increment.** GAP-DRIVING-001, -003, -006, -007 and
  -009, and four framing gaps. `gapTransportAndControl`: the runs that stop
  the S-CORE communication and the runs of the observation scenario.
  `gapProductLineAdmission`: the member decision that amends ADR 0014.
  `gapAdoptionAndRights`: no adoption approval, no rights clearance.
  `gapBoundedCloudCampaign`: the machines are stopped, and the remaining
  allowance goes to a later increment.
- **Withdrawn.** None.

The bench's own limits are in its README:
[Known limits](../../implementation/closed-loop-driving-bench/README.md#known-limits).

## Next obligation and execution limits

The increment ended at its baseline decision. Use the reviewed revision's
**Method Check** export to see the state of the model-content gates; it is not
proof that earlier engineering work is complete. A later increment takes up
what the baseline deferred. That includes a merged-bench run with its evidence
records and the cases no recorded run judged. It also includes the member
decision that amends ADR 0014 and the clearances. Do not read the baseline as a
passed runtime gate.

Before deep adoption, involve upstream maintainers and resolve source,
checkpoint and data-use terms. Before a paid cloud run, refresh the regional
quote, capacity/storage and available credit; obtain campaign authorization and
verify bounded shutdown plus evidence export. Starting an increment does not
launch compute or authorize spend.

## Check a model change

Run these repository checks:

- `sysand sync`
- `python scripts/check_repo.py`
- `python scripts/smoke_test.py`

Then run `python -m pytest -q` on these test files:

- `tests/test_closed_loop_driving_framing.py`
- `tests/test_closed_loop_driving_operational_context.py`
- `tests/test_closed_loop_driving_capability_classification.py`
- `tests/test_closed_loop_driving_needs.py`
- `tests/test_closed_loop_driving_requirements.py`
- `tests/test_closed_loop_driving_functional_architecture.py`
- `tests/test_closed_loop_driving_logical_architecture.py`
- `tests/test_closed_loop_driving_physical_software_realization.py`
- `tests/test_closed_loop_driving_variability_configuration.py`
- `tests/test_closed_loop_driving_verification_evidence.py`
- `tests/test_verification_model_invariants.py`
- `tests/test_ple_authority_model.py`
- `tests/test_ple_authority_receipts.py`
- `tests/test_trace_allocation_completeness.py`
- `tests/test_views_per_phase.py`
- `tests/test_check_naming.py`

These are repository/lexical checks, not SysML semantic or runtime verification.
Use `python scripts/validate_sysml.py` when a supported licensed validator is
available, or request maintainer-run **Privileged Syside Validation** on the
reviewed head. The views and their published artifacts must come from that
Syside run; no hand-drawn substitute establishes model validation.

# Driver-assistance increment

A product line that requires every member product to brake for a vehicle ahead
cannot rely on demonstration videos. It cannot take in a new driving application
on the strength of those videos. It needs a verdict: for each requirement and
each scenario, did the application warn and brake as required, in a run that
others can repeat? This increment asks that of a camera-only driver-assistance
application, [VisionPilot](https://github.com/autowarefoundation/vision_pilot)
of the Autoware Foundation.

**Status: baselined (Phase 11).** The baseline accepts the model of phases 0
to 10 and the bench as built. As evidence, it accepts the judged session S1 of
2026-11-21 at bench commit 508649ba. In that session, three cases are a fail,
five are inconclusive, and one is a pass. No product-line admission, safety,
compliance or type-approval claim follows; see
[Baseline (Phase 11)](#baseline-phase-11).

## Authoritative frame

- [Shared driver-assistance boundary](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_system.sysml):
  the candidate, its VisionPilot feature link, integration assumption, gaps and concerns.
  The simulation assumptions and probe results belong to the verification bench.
- [Original framing](https://github.com/de4sdv/DE4SDV/blob/1ff71fdc0f48bb41aa18f00f38f8d5caf53c6735/textual-notation-of-model/packages/features/driving/driver_assistance_framing.sysml):
  `INC-DRIVING-002`, its engineering question, charter, scope and baseline
  decision. Use this record for the original scope labels.
- [SysML variability and configuration](../../textual-notation-of-model/packages/features/driving/driver_assistance_variability_configuration.sysml):
  the Phase 9 configured product DRIVING-CONFIG-002, bound to the receipt of
  its feature configuration.
- [SysML verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml):
  the Phase 10 cases, the evidence record of a run, and the claims. It also
  holds the evidence of record of the judged session S1 with the status of each
  case. The [assurance view](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md#driverassistanceassuranceview)
  shows the supporting argument.
  The tag `baseline/pre-mbple-consolidation-2026-12` preserves the original verification file.
  The shared model references three fields in each [S1 record](../../implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/records.json)
  instead of copying machine-specific values.
  Verification owns the System 2 environment. The limits on approval, warning
  modes and tuning now trace to the simulation assumption and the warning
  and verdict concerns.
  [BL-DRIVING-002-P11](../../configuration-management/baselines/bl-driving-002-p11.md)
  records the limits of S1. The session reader uses the model at the requested
  commit. It reports missing or ambiguous sources instead of guessing. The move
  does not transfer a verdict to a new build.
- [Requirements table](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistancerequirementsview):
  the criteria for a vehicle target and the limits of a simulation result.
- [Upstream provenance](../../textual-notation-of-model/packages/features/driving/upstream.md#visionpilot)
  and the
  [questions for the maintainers](../../textual-notation-of-model/packages/features/driving/upstream.md#questions-requiring-upstream-engagement).

Orkun Yilmaz owns the increment. One identity covers phases 0 to 11.
Closed-loop verification belongs to Phase 10 of this increment. A readiness
probe comes before the architecture rests on what it tests.

## The engineering question

> The product line requires a collision warning and braking for a vehicle
> target. Criteria derived from UNECE R152 judge a camera-only
> driver-assistance application's closed-loop behavior in simulation, with its
> commands on the Eclipse S-CORE command path. Does the application request
> that warning, shown on the AAOS SDV display and sounded, and command that
> braking? A verdict for each requirement and scenario answers this. A
> recording of a run that looks right does not.

The increment supports one decision on how the candidate goes forward. It goes
forward on its own warning and braking, with named additions from the platform,
or not at all. The additions are named from the requirements that fail and from
the gaps of this increment; the increment builds none of them. A fail is a
result to record. It is no reason to change a scenario or a criterion until the
candidate passes.

## What the increment judges

| In scope | Out of scope |
|---|---|
| The warning request and the braking for a stationary and for a slower moving vehicle target ahead. | Pedestrian and bicycle targets. |
| The collision warning that the AAOS SDV gives the driver in two modes: on its display and as a sound. Scope covers whether each mode is given, and when, relative to the warning request and to the start of emergency braking. | How well the candidate holds speed, distance and lane. These functions run; no case judges them. |
| Two scenarios in which neither a warning nor braking is due, taken from the false-reaction scenarios of the regulation. | The candidate's lane-departure warning and lane-departure avoidance. They come with the application; no case judges them. |
| Criteria for a vehicle target derived from UNECE R152, each with what a simulation cannot show. | The candidate's intelligent speed assistance, which its documentation bases on speed-limit map data. No run of this increment gives it map data, and no case judges it. |
| The candidate's commands reach the simulated vehicle, and its warning request reaches the AAOS SDV, through Eclipse S-CORE; no bypass. | The candidate's hands-free mode as a product function: driving one lane of a highway without the driver's hands. The candidate drives the vehicle in the runs, but no case judges the mode. |
| A pass or a fail for each requirement and scenario, bound to the candidate revision that ran. | Driver monitoring, driver override and deactivation. |
| | The haptic mode of the collision warning and whether a driver perceives the warning. The regulation's further rules on the warning signals: their description, the failure and unavailability signals, check at ignition, and visibility in daylight. The regulation asks for the warning in at least two modes. This increment judges two, the warning on the display and the sound, by whether and when each is given. The product line's requirement of a collision warning to the driver is answered that far and no further. |
| | Changing the Autoware-based AEBS or reusing its evidence for this candidate. |
| | Training the candidate's networks, or tuning the candidate or a scenario until a case passes. |
| | On-road operation, production readiness, safety approval, compliance, type approval or certification. |

The scope is one configuration and at most ten requirements. Phase 5 derives
those requirements from the product line's requirements on the collision
warning, the emergency braking and the false reaction. The regulation-derived
criteria of record are in
[`aebs-regulatory-source.yaml`](../../methodologies/sysmod-sysmlv2/pilots/aebs-regulatory-source.yaml);
the clauses for a vehicle target are not yet anchored there.

## Concerns (Phase 1)

A verdict is only useful if it answers the questions of the people who rely
on it. Phase 1 names those questions: one concern per question of the
in-scope items, held by the parties whose interest it states. The occupants
and the road users hold their own concern beside the engineering roles. Each
concern uses the SAF or DE4SDV type that matches the question. The
viewpoint of each view frames the concerns it addresses. The requirements
table frames the vehicle-target criteria concern. The needs table identifies
what a verdict must cover. The assurance view shows the records, assumptions
and gaps that limit each claim. No verdict transfers to another build.

- **Vehicle target and no reaction:** `vehicleTargetResponseConcern`. The
  vehicle warns its driver and brakes when a collision with a vehicle ahead is
  imminent, and does neither otherwise. Operational capability; vehicle
  occupants and road users. Answered by the operational story of Phase 2.
- **Vehicle target, braking:** `emergencyBrakingIndependenceConcern`. Which
  software element of the candidate realizes the emergency braking, and how
  its braking command keeps the independence of the protected emergency
  command path. Physical functional mapping; safety experts and product-line
  engineers. Answered in Phase 8, by the physical-logical mapping and by the
  view of the claimed path; the lifecycle decision turns on it.
- **Driver warning:** `driverWarningSequenceConcern`. The sequence from the
  warning request to the display, the sound and the start of the emergency
  braking. System process; the driver as a vehicle occupant, and safety
  experts. Answered by the system process of Phase 6.
- **Eclipse S-CORE command path:** `scoreCommandAndWarningPathConcern`. The
  driving command and the warning request pass from the candidate through the
  S-CORE path, with no exchange beside it. Physical internal exchange of the
  realization that Phases 6 to 8 decide; the candidate's boundary stays as
  Phase 0 draws it. Systems engineers and product-line engineers. Answered by
  the view of the claimed path in Phase 8.
- **Criteria for a vehicle target:** `vehicleTargetCriteriaConcern`. Each
  criterion traced to the regulation, to the product-line requirement it
  judges and to whose obligation it is, with what a simulation cannot show.
  Regulatory scope without a compliance claim; compliance engineers and
  verification engineers. Answered by the requirements of Phase 5.
- **Verdicts:** `candidateVerdictConcern`. A pass or a fail for each
  requirement and scenario, bound to the candidate revision that ran. A fail
  that the simulated camera image may explain stays a fail. Argumentation
  assurance; product-line engineers and verification engineers. Answered in
  Phase 10.

The Phase 1 gates check that each concern has native stakeholders and a
frame, and that one concern is not the boundary concern. They do not judge
whether the stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context and story (Phase 2)

Phase 2 implements the boundary that Phase 0 draws and does not move it. The
[operational context](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_operational_context.sysml)
holds the candidate as a black box and the System 1 parts around it.
The [context and story views](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistanceoperationalcontextview)
show the same candidate that performs the functions in ADAS/AD.

- **System of interest:** `candidateSystem`, typed by
  `DriverAssistanceSystem`, the shared system of interest. No nested parts
  until the architecture phases.
- **Context:** the vehicle, the road environment, a stationary vehicle target,
  a moving vehicle target, and the driver. It also includes the Eclipse S-CORE
  path (`SCORECommandAndWarningPath`) and the AAOS SDV (the guest definition of
  INC-MW-011, imported alone) with the warning presentation. The S-CORE path
  and the AAOS SDV stay outside the candidate, as the Phase 1 concern on the
  path says.
- **Flows across the boundary:** the front-camera image and the vehicle speed
  in; the driving command and the warning request out, both through the
  S-CORE path. The driver only receives the collision warning.
- **Story:** `driverAssistanceStory` includes one use case per scenario.
  `SC-DRIVING-012` has a stationary vehicle target ahead, and `SC-DRIVING-013`
  has a slower moving vehicle target ahead. `SC-DRIVING-014` has a stationary
  vehicle just outside the guard pipes of a curve. `SC-DRIVING-015` has a
  vehicle ahead that turns off at a corner while the vehicle goes straight on.
  The last two follow situations of the regulation's false-reaction scenarios.
  Phase 2 proposes them; Phase 5 confirms the selection and states the
  criterion (`gapVehicleTargetCriteria`).
- **Declared conditions:** the candidate's documentation declares its
  hands-free mode only for highways and motorways with clearly marked lane
  lines, in fair weather and visibility. Those conditions apply at up to 70
  mph, away from construction zones and roadwork, with a human driver
  supervising it at all times. Supervision falls under driver monitoring, which
  is out of scope, so the road, the weather and the speed place each scenario.
  `SC-DRIVING-012` and `SC-DRIVING-013` are set on a highway-type road in fair
  weather, inside these conditions. `SC-DRIVING-014` and `SC-DRIVING-015` lie
  outside them, since a tight curve and a turn at a corner are no highway
  situations. They stay in the scope, and Phase 10 reports their runs apart
  (`gapDeclaredOperatingConditions`).
- **Views:** a context view and a story view. The story view also frames
  `vehicleTargetResponseConcern`, which Phase 1 says the story answers.
- **System 2 stays out:** CARLA, the cloud hosts, the scenario runner, the
  evaluators, the capture and the recordings stay in
  `driverAssistanceVerificationEnvironment` in shared verification. The
  `driverAssistanceVerificationSystem` performer keeps all nine cases and
  the link to `GAP-DRIVING-014`.

`tests/test_driver_assistance_operational_context.py` pins the boundary, the
bindings, the scenarios, the flows, the views and the traces to the concerns,
assumptions and gaps.

## Capability classification (Phase 3)

The [ADAS/AD classification view](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistanceclassificationview)
shows only `visionPilotDrivingStack`. The
[SysML classification](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_capability_classification.sysml)
links it to `drivingStackVariability` and `gapCandidateAdmission`.

The VisionPilot reference configuration is valid. The scope does not admit
it. This classification admits nothing. The driving application choice
remains deferred. The configuration omits Autoware and LiDAR. It selects adaptive
cruise control and lane-keep assist outside the governed scope. The
driver-assistance cases judge neither function.

- **Inputs and outputs:** VisionPilot reads the front camera and vehicle
  speed. It requires Linux. ROS 2 is a build option. At the pinned upstream
  revision, only that build carries steering and acceleration to a vehicle.
  The DE4SDV build adds an S-CORE interface. The feature model derives the
  adapter for VisionPilot and Eclipse S-CORE.
- **Other functions:** The selected functions already have features.
  The application's lane-departure warning and avoidance,
  intelligent speed assistance, and hands-free mode get no record of their
  own either. They come with the application, and no case judges them.
- **Display:** ADR 0026 makes the display common to every planned member.
  The feature model keeps `hmiDisplay` optional only so that configurations
  which are not members can leave it out.

The proposed scope change keeps Vehicle-Target AEBS and the independence of
the protected emergency command path common. VisionPilot sends braking in
its one driving command. The candidate has no independent protected emergency
command path. How a member would meet both obligations remains open.
See `gapNoSeparateEmergencyFunction` in the shared driver-assistance system.

Three items are open.

1. Should the scope retain, narrow or reclassify the common Autoware runtime?
   The configuration check represents that runtime only by Linux. It does not
   decide whether emergency braking needs Autoware and ROS 2.
2. Can VisionPilot share S-CORE Integrated or does it need its own mode?
   The configuration realizes that mode, but each alternative characterizes
   exactly one planned member. ADR 0023 assigns this one to Autoware.
3. Should an acoustic warning be common (`gapDriverHmiInProductLine`)?

`tests/test_driver_assistance_capability_classification.py` pins the
candidate, its two traces, the two comments and the view. The Phase 3 gate
checks only that each recorded characteristic is a feature candidate or
deferred scope; review judges the classification.

## Stakeholder needs (Phase 4)

The [stakeholder needs](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_needs_requirements.sysml)
say what the parties of the Phase 1 concerns expect of the candidate. Each
need is held by the parties it serves and leads its source with the concern
it comes from. Each has one planned stakeholder review on the Phase 2
scenarios it covers, carried out by the roles that check the answer.
The [ADAS/AD tables](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistanceneedsview)
show the needs, planned reviews and requirements.

- `NEED-DRIVING-008`: the candidate requests the warning and commands the
  braking when a collision with a stationary or a slower moving vehicle ahead
  is imminent. Vehicle occupants and road users. Reviewed by `SC-DRIVING-016`
  on `SC-DRIVING-012` and `SC-DRIVING-013`.
- `NEED-DRIVING-009`: no warning and no emergency braking when no collision is
  imminent. Vehicle occupants and road users. Reviewed by `SC-DRIVING-017` on
  `SC-DRIVING-014` and `SC-DRIVING-015`.
- `NEED-DRIVING-010`: a warning request at the candidate's boundary, so that
  the AAOS SDV warns the driver on its display and as a sound. Vehicle
  occupants. Reviewed by `SC-DRIVING-018` on `SC-DRIVING-012` and
  `SC-DRIVING-013`.
- `NEED-DRIVING-011`: each run identifies the candidate revision and the
  configuration it ran with. Verification engineers and product-line
  engineers, who use the run identity in their own work. Reviewed by
  `SC-DRIVING-019` on all four scenarios.

Three concerns get no need of their own. They cover the vehicle-target
criteria, the Eclipse S-CORE path of the command and warning request, and the
independence of the braking command. Their roles check the answer rather than
use it, so each is a question for a planned review. `NEED-DRIVING-008` names
all three in its source, and `SC-DRIVING-016` asks them. The planned reviews,
not the needs, ask that no autopilot, replay or overlay acts instead of the
candidate. No need states a number: Phase 5 derives the criteria, their limits
and the time of the warning before the braking. Phase 4 kept VisionPilot's
runtime contract at the pinned revision as a comment for Phase 5, whose
rationales now state it. Only its ROS 2 build reads a live speed and commands a
vehicle, and its warnings reach only its own visualization and log. The
speed-following, lane-keeping and lane-departure functions get no need, since
no case judges them.

`tests/test_driver_assistance_needs_requirements.py` pins the needs, their
holders and sources, the planned reviews and their scenarios, and the
wording a need may not use. The Phase 4 gates check that each need has a
statement, a stakeholder, a source, a rationale, and a planned review. Review
judges whether the needs are the right ones.

## Requirements (Phase 5)

The [requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_needs_requirements.sysml)
derive what the candidate driver-assistance system shall do from the four
needs. There are nine, within the scope's cap of ten. Each has one subject,
the candidate, one verification method and its success criteria. Five are
functional; Phase 6 allocates each of those to a function.

- `REQ-DRIVING-036` `reqEmergencyBrakingForImminentCollision`, from
  `NEED-DRIVING-008`, functional, test: commands 5.0 m/s² or more while
  avoiding a vehicle ahead needs that much.
- `REQ-DRIVING-037` `reqImpactSpeedWithinLimit`, from `NEED-DRIVING-008`,
  performance, test: when a collision is imminent, hits the vehicle ahead no
  faster than the regulation's limit for a car.
- `REQ-DRIVING-038` `reqDrivingCommandOverSCORE`, from `NEED-DRIVING-008`,
  design constraint, test: gives its driving command only over the Eclipse
  S-CORE path.
- `REQ-DRIVING-039` `reqDetectableDrivingCommand`, from `NEED-DRIVING-008`,
  design constraint, analyze: gives each driving command in a detectable form.
  That form lets the actuation detect loss, delay, repetition, or corruption on
  the Eclipse S-CORE path.
- `REQ-DRIVING-040` `reqWithholdWarningRequest`, from `NEED-DRIVING-009`,
  functional, test: starts its warning request only while a collision is
  imminent.
- `REQ-DRIVING-041` `reqWithholdEmergencyBraking`, from `NEED-DRIVING-009`,
  functional, test: starts an emergency braking only while a collision is
  imminent.
- `REQ-DRIVING-042` `reqWarningRequestBeforeEmergencyBraking`, from
  `NEED-DRIVING-010`, functional, test: requests the warning when a collision
  is imminent. It gives the warning request at least 1.0 s of simulation time
  before the emergency braking starts.
- `REQ-DRIVING-043` `reqWarningRequestOverSCORE`, from `NEED-DRIVING-010`,
  design constraint, test: gives its warning request to the AAOS SDV only over
  the Eclipse S-CORE path.
- `REQ-DRIVING-044` `reqRecordCandidateIdentity`, from `NEED-DRIVING-011`,
  functional, test: records its candidate identity before its first driving
  command of each run. That record captures the upstream revision, the local
  difference, the SHA-256 of each network and configuration file, and the
  launch settings, verbatim.

The requirement definition table for the criteria concern shows each
requirement with its statement, source, rationale, verification method and
success criteria. It answers the criteria concern of Phase 1,
`vehicleTargetCriteriaConcern`. Each vehicle-target criterion's source and
rationale name the regulation provision, the judged product-line requirement,
whose obligation it is, and what a simulation cannot show.

**The terms that carry the criteria.** The package defines each term once.

- A collision is *imminent* when two conditions hold for a vehicle ahead in the
  lane. First, the *time to collision* is at most 4.0 s from that vehicle ahead
  in its lane. Second, the vehicle would have to brake at 1.0 m/s² or more to
  match that vehicle's speed just as it reaches it. That braking rate is the
  *needed deceleration*: the square of the closing speed over twice the
  distance. The regulation gives the word no value; both values are the owner's
  decision of 2026-11-14. The tests of the regulation judge a run from a time
  to collision of 4 s on. With 1.0 m/s², in every setting at a constant
  approach speed the collision becomes imminent at least 1.11 s before 5.0 m/s²
  is needed. That margin leaves room for the warning lead of 1.0 s. At the
  speeds and times to collision in the regulation's guidance, the vehicle ahead
  that turns off needs 0.47 to 0.67 m/s². The stationary vehicle beyond the
  curve stands outside the lane, so neither collision is imminent.
- *Emergency braking* is a command of the candidate for a deceleration of at
  least 5.0 m/s². It starts with the first such command after a command for
  less. The regulation calls any braking demand of the system an emergency
  braking. The requirements take its 5.0 m/s² demand value as the bound because
  the candidate brakes for its speed control with the same planner. When it
  slows the vehicle for a curve or for a vehicle ahead by less, that is no
  emergency braking.
- A *setting* is a scenario with an approach speed and its tolerance. They
  cover the stationary target of `SC-DRIVING-012` at 20, 42 and 60 km/h. They
  also cover the target of `SC-DRIVING-013`, moving at 20 km/h, at 30 and 60
  km/h. The other settings are the curve of `SC-DRIVING-014` at 30 km/h and the
  vehicle ahead of `SC-DRIVING-015` at 40 km/h. The speeds of the first two
  scenarios are test speeds of the regulation, those of the last two come from
  its guidance. Each setting runs twice, and both runs count.
- A *judged run* is a run of `SC-DRIVING-012` or `SC-DRIVING-013` that meets
  the regulation's test approach. The vehicle travels straight, its centre line
  within 0.2 m of that of the target, for at least 2 s before the *functional
  part*. That part starts at the latest instant with approach speed within
  tolerance and with a time to collision of at least 4 s. It ends when the
  vehicle hits the target or comes to its speed. A run that misses this, or has
  no functional part, is reported with what it missed and is not judged. A
  setting is judged when both of its runs are. A setting with an unjudged run
  meets none of the criteria of `REQ-DRIVING-036`, `REQ-DRIVING-037`, and
  `REQ-DRIVING-042`. `REQ-DRIVING-038` and `REQ-DRIVING-043` name a further run
  of `SC-DRIVING-012` that stops the Eclipse S-CORE path. That run is no run of
  a setting and no judged run; only their stop clauses read it (the stop-run
  decision of 2026-11-18).

**Whose obligation each criterion is.**

- The candidate's: the braking demand, the speed at impact, and the warning
  request with its lead of 1.0 s. It also owes no warning request or emergency
  braking starting when no collision is imminent, its driving-command form, and
  its identity record. For the speed at impact, the simulated vehicle and its
  brakes stand in for a real one.
- The Eclipse S-CORE path's and the AAOS SDV's: 0.2 s of that lead. Each
  warning mode, on the display and as a sound, is due within 0.2 s of
  wall-clock time after the request. While the simulation runs no faster than
  wall-clock time, each mode comes at least 0.8 s before the start of the
  emergency braking. Phases 6 to 8 allocate it.
- The product's that holds the Eclipse S-CORE path: rejecting a driving command
  whose loss, delay, repetition or corruption the actuation can detect
  (`REQ-MW-006`).
- System 2's: the settings, the scenarios, the simulated configuration, and a
  simulation running no faster than wall-clock time. In each run of
  `SC-DRIVING-014` and `SC-DRIVING-015`, it also records the speeds and times
  to collision that the guidance names.

A run shows nothing of what a simulation cannot show of a criterion; the
rationale of each criterion names it. Among those are the regulation's
prescribed target, the measured road surface, the illumination, and the test
masses. They also include the service brakes and the anti-lock function of a
real vehicle.

**Values set in Phase 5.** Each is a choice of this increment, not of the
regulation:

1. A collision is imminent only when two conditions hold together. Time to
   collision is at most 4.0 s, and needed deceleration is at least 1.0 m/s².
   Both values are the owner's decision of 2026-11-14. The regulation gives
   the word no value.
2. The emergency braking starts with the first command for 5.0 m/s² or more
   after a command for less. The regulation calls any braking demand an
   emergency braking. It asks for at least 5.0 m/s² once a collision is
   imminent. The bound separates the candidate's speed control from emergency
   braking, since both use the same planner. A demand below 5.0 m/s² may
   therefore come before the warning request; the regulation would count the
   lead from it.
3. Emergency braking is due while 5.0 m/s² is needed to avoid the vehicle
   ahead. This is a condition of the world rather than a detection by the
   candidate.
4. The relative approach speed selects the impact-speed limit and is taken when
   the collision becomes imminent. The regulation takes the test speed. At a
   constant approach speed the two are the same.
5. The warning request is due in every imminent collision. The regulation asks
   for the warning above the relative speed where the vehicle can still avoid
   the collision. The need asks for it in every imminent collision, and the
   requirement follows the need.
6. 0.2 s of the lead of 1.0 s is the share of the S-CORE path and the AAOS SDV.
   The regulation asks for the driver warning at the latest 0.8 s before
   emergency braking starts.
7. The limits are those of a car in running order, because the simulated
   vehicle carries no load.
8. Each setting runs twice and both runs count. A run that misses its criterion
   stays in the result with no repeat taking its place. The regulation allows
   one repeat. A setting whose runs are not both judged meets none of the
   criteria that rest on judged runs.
9. The functional part starts at the latest instant that the approach allows,
   so the bench does not choose it.
10. `REQ-DRIVING-040` and `REQ-DRIVING-041` bind the start of a warning request
    and of an emergency braking in every run. This includes `SC-DRIVING-012`
    and `SC-DRIVING-013` before the collision becomes imminent. They bind the
    start because braking can end the imminence while the warning or the
    braking goes on.
11. Approach speeds for scenarios without a reaction come from the regulation's
    guidance. That guidance gives their speeds and times to collision; System 2
    records the rest in each run.
12. For emergency-braking independence from the S-CORE path, the candidate
    gives a driving command whose path faults actuation can detect. Those
    faults are loss, delay, repetition, or corruption. Rejecting a faulty
    command is the share of the product holding the path (`REQ-MW-006`). An
    analysis of the realization of Phase 8 shows it.

The rationales state VisionPilot's runtime contract at the pinned revision,
which Phase 4 kept as a comment for Phase 5; the comment is gone. They cite
the files of the application by file name and line, and
[upstream.md](../../textual-notation-of-model/packages/features/driving/upstream.md#visionpilot)
gives each with its path.

`tests/test_driver_assistance_requirements.py` pins the requirements, their
needs, kinds, methods, and the values carried by each statement, rationale, and
criterion. It also pins the terms, gap record, table, disallowed statement
wording, and path of each file cited by a rationale. The Phase 5 gates check
that each requirement has a statement, derives from a need, has one subject,
and has one verification method. Review judges whether they are the right ones.

## Functional architecture (Phase 6)

The [functional architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_functional_architecture.sysml)
breaks the candidate driver-assistance system down into four functions, in the
order of one step:

- **`identifyCandidate`** records the candidate identity before the first
  driving command of each run;
- **`assessVehicleAhead`** perceives the lane and the closest vehicle ahead in
  it from the front-camera image. Using the vehicle's speed, it computes the
  time to collision, needed deceleration, and whether a collision is imminent.
- **`requestWarning`** starts the warning request at the boundary when a
  collision becomes imminent, and starts none while no collision is;
- **`commandVehicle`** gives the one driving command: none before the identity
  is recorded, lane and speed following below 5.0 m/s² of deceleration, and
  the emergency braking.

They are leaf actions of the functional flow
`DriverAssistanceFunctionalFlow`. The flow takes the front-camera image and
the vehicle speed of Phase 2 in, and gives the driving command and the warning
request out. Inside, the functions exchange the assessment of the vehicle
ahead, the state of the warning request and the record of the candidate
identity. The functions state what the system must do, not what the candidate does at its
inspected revision. That revision has no warning output at its boundary
(`gapWarningOutput`). Phase 8 maps the functions to software.

Three decisions shape the functional architecture:

- **One command path.** The emergency braking is a mode of `commandVehicle`,
  not a second source of commands, and only `commandVehicle` gives a driving
  command. The braking leaves in the driving command, as the term of Phase 5
  allows. Whether the candidate's braking can stand for the common capability
  stays open (`gapNoSeparateEmergencyFunction`); a function apart from the
  command would decide it in advance.
- **The warning request first.** `requestWarning` starts the request with the
  imminence of the collision. `commandVehicle` takes the state of the request
  and starts an emergency braking only after it. In each setting at a constant
  approach speed, the collision becomes imminent at least 1.11 s before 5.0
  m/s² is needed. That interval gives the lead of `REQ-DRIVING-042`.
- **A command the actuation can check.** Each driving command leaves the
  system with its issue time, a sequence count and a check value. By them the
  actuation can detect a delay, a loss or a repetition, and a corruption of
  the command on the path (`REQ-DRIVING-039`). Rejecting what it detects is
  the share of the product that holds the path (`REQ-MW-006`), which Phase 8
  allocates.

Each requirement except two is allocated (`allocatedTo`) to the functions that
carry it. That covers the five functional requirements the gate asks for, plus
impact speed and command form on `commandVehicle`. `REQ-DRIVING-038` and
`REQ-DRIVING-043`, the Eclipse S-CORE path of the driving command and of the
warning request, are carried by no function. They constrain how the two
outputs travel to the actuation and to the AAOS SDV, and Phase 8 places the
S-CORE elements on those exchanges. An allocation assigns responsibility only;
it claims no satisfaction.

The system in operation is the process `DriverAssistanceSystemProcess`. Its
participants are the parts of the operational context of Phase 2, each acting
as the swim lane of its functions. The vehicle's front camera and motion
sensing give the image and the speed. The S-CORE path carries the driving
command to the actuation and the warning request to the AAOS SDV warning
presentation. That presentation gives the driver the collision warning on the
display and as a sound. The process answers the Phase 1 concern
`driverWarningSequenceConcern` with the sequence and its times:

- the warning request at the boundary at least 1.0 s of simulation time before
  the start of the emergency braking (`REQ-DRIVING-042`);
- each mode of the warning within 0.2 s of wall-clock time after the request.
  This 0.2 s budget is the share of the S-CORE path and the AAOS SDV, which
  Phase 8 divides between them;
- while the simulation runs no faster than wall-clock time, each mode comes at
  least 0.8 s before the emergency braking. Keeping that simulation pace is the
  obligation of System 2.

The modes of `DriverAssistanceModes` follow from the requirements. Identifying
lasts until the identity is recorded, with no driving command, and assisting
holds while no collision is imminent. Warning holds while a collision is
imminent before emergency braking, and emergency braking lasts until the
collision is no longer imminent. The conceptual interfaces are the four ports
of `DriverAssistanceFunctionalBoundary`, the system at its boundary. The inputs
are the image and the speed, each with its time, and the outputs are the
driving command and warning request. Their items carry ISQ quantities; no
vehicle signal specification is used, and the signal typing starts at Phase 8.

The [ADAS/AD index](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistancefunctionbreakdownview)
lists five views, one per SAF question:

- the breakdown `driverAssistanceFunctionBreakdownView`, which lists the items
  and the four functions of the flow but draws no item flows;
- the matrix `driverAssistanceRequirementFunctionMappingView`, with the
  requirements in rows and the functions in columns;
- the process `driverAssistanceSystemProcessView`, with its participants as
  swim lanes and the items that cross the boundary;
- the table `driverAssistanceModeDependenceTableView` of the modes and what
  the functions that depend on them do in each;
- the tree `driverAssistanceFunctionalInterfaceView` of the four port
  definitions, each with its directed item.

`tests/test_driver_assistance_functional_architecture.py` pins the functions,
their flows and allocations, the process with its times, the modes, the
interfaces and the five views. The Phase 6 gates check that a function exists
and that each functional requirement is allocated to one. Review judges whether
they are the right ones.

## Logical architecture (Phase 7)

The
[logical architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_logical_architecture.sysml)
answers what technology-independent logical elements realize the four
functions. The decomposition subject is the system of interest itself.
`DriverAssistanceLogicalSystem` specializes the functional boundary of Phase 6,
keeps its four ports, and owns the system's inside, one level below the
boundary. The context elements of Phase 2 stay outside and undivided. The
local views and the standalone assignment use `driverAssistanceLogicalSystem`.
It depicts the context's `candidateSystem`, not a second system.

The owner decided on four logical elements, one per function (2026-11-15):

- **Identity recorder** carries the identification of the candidate. The record
  covers the network and configuration files of the other elements and comes
  before any command. Therefore, Phase 8 realizes it beside the software that
  gives the commands.
- **Vehicle-ahead assessor** carries the assessment of the vehicle ahead and is
  the one producer of the assessment that both decisions take. It is the only
  element that reads the front-camera image (`gapCameraImageAndGeometry`).
- **Warning requester** carries the request of the collision warning and is its
  only source. It stands alone so that Phase 8 can place the request on a
  realization of its own (`gapWarningOutput`).
- **Driving commander** carries the commanding of the vehicle and is the one
  command source. Emergency braking is a mode of its one function
  (`gapNoSeparateEmergencyFunction` stays open).

`DriverAssistanceResponsibility` assigns each of the four functions to its own
logical element. The nested allocations refer to the functions that carry the
Phase 6 requirements. The standalone system and the vehicle use the same
assignments. They do not establish realization, deployment or runtime results.
The exchanges are connections between typed ports. The boundary
items are delegated from the inherited ports. The front-camera image goes to
the assessor, and the vehicle speed goes to the assessor and the driving
commander. The driving command leaves from the driving commander, and the
warning request leaves from the warning requester. Inside, the assessment goes
from the assessor to the warning requester and to the driving commander. The
warning state goes from the warning requester to the driving commander. The
candidate record goes from the identity recorder to the driving commander. The
warning state carries the order of REQ-DRIVING-042 across two elements, and the
candidate record that of REQ-DRIVING-044. Nothing runs from the driving
commander to another element. REQ-DRIVING-038 and REQ-DRIVING-043 stay with
Phase 8, which carries them through the elements it places on the path. Phase 8
places each exchange on a technology. No element, port or exchange names a
computer, a process, a transport or a signal catalogue.

What crosses the boundary agrees in three places: operational-context boundary
flows, Phase 6 ports, and Phase 7 delegations. No state output crosses the
boundary: no requirement asks for one, and a port would need an item of
Phase 6. There is no driver input because the driver only receives. There is no
configuration port because the configuration is read at start and the
calibration travels with the image. Phase 7 shows no timing: whether the reused
path carries the warning in time is for the readiness probe of Phase 8 to show.

Three concerns of this phase are held by the parties they serve. System
architects and software developers hold the structure, while system architects
and verification engineers hold the function mapping. Systems engineers and
software developers hold the internal exchanges. One view answers each concern,
following the method's list of views per phase. The structure is a tree of the
SAF System Structure Definition viewpoint. The mapping is a matrix of function
by logical element of the System Function Mapping viewpoint. The exchanges are
an interconnection of the System Internal Exchange viewpoint. The phase
publishes three views, listed in
[`VIEWS.md`](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistancelogicalstructureview).

`tests/test_driver_assistance_logical_architecture.py` pins the system, the
elements and their ports, the exchanges, the allocations, the views and the
guide.

## Physical and software realization (Phase 8)

The
[physical and software realization](../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_physical_software_realization.sysml)
answers what software, hardware, and deployment elements realize the four
logical elements. It also states which technology carries the driving command
and the warning request. On 2026-11-15, the owner chose to make the
candidate's process an Eclipse S-CORE application through a DE4SDV S-CORE
interface module. That module adds an S-CORE branch beside the existing
interface selection in the application's main function, before its loop. In the
loop, it adds one hand-off of the warnings that the planner already computes.
The decision logic of the candidate is unchanged. Every build on the S-CORE
path carries this change, which upstream has not merged. Therefore, every
verdict names the build, 014e0e7a with the DE4SDV S-CORE interface, and the
REQ-DRIVING-044 candidate record carries the difference
(`gapCandidateBehaviorUnverified`).

On 2026-11-18, the owner chose that nothing goes upstream before the scenarios
of Phase 10 have run in CARLA. After those runs, the VisionPilot maintainers
receive a draft of the warning output and the interface seam with the results.
Nothing is posted without the owner (the upstream contact decision of
2026-11-18).

The candidate stays one process. Six software elements carry the four logical
elements:

- **Identity recording application** carries the identity recorder as a
  separate S-CORE application started first. It hashes every configuration,
  calibration, manifest, and network file that the candidate's process reads.
  It then publishes the candidate record on an mw::com event. The candidate
  publishes no driving command before the record has arrived.
- **Camera interface** (DE4SDV) and **perception and fusion** (upstream,
  unchanged) carry the vehicle-ahead assessor. The camera interface hands the
  newest image to the loop and counts dropped images. The candidate's fusion
  takes two processed frames as 0.1 s apart. Therefore, Phase 10 judges no run
  with a dropped image in its judged window. The candidate computes no time to
  collision, needed deceleration, or imminence, so the assessment is realized
  in part. Phase 10 judges the imminence from the simulator's ground truth.
- **Safety guardian planner** (upstream, unchanged) carries both the warning
  requester and the driving commander. Both share the planner module because
  forward-collision warning and emergency braking are two ranges of one planned
  acceleration (`gapNoSeparateEmergencyFunction` stays open). Its warnings go
  to the warning request publisher. The warning state that Phase 7 passes from
  the requester to the commander has no realization in the candidate.
- **Vehicle interface** (DE4SDV) carries the driving commander's output. It
  adds the issue time, a sequence count, and a 32-bit cyclic redundancy check
  value, and publishes the command on an mw::com event.
- **Warning request publisher** (DE4SDV) carries the warning requester's
  output: it publishes the warning request on an mw::com event.

Each logical element is allocated to the elements that carry it, for seven
allocations in all. An allocation is a responsibility assignment, not a
deployment or runtime claim. The vehicle interface carries
`reqDrivingCommandOverSCORE` and the warning request publisher
`reqWarningRequestOverSCORE`, each by a dependency from its definition.

The S-CORE path and the AAOS SDV stay outside the candidate, as Phase 0 drew
them. Their realizations on the bench carry no logical element. They are the
actuation adapter (an S-CORE application with a simulator client), the SOME/IP
gateway of the S-CORE services, and the SDV Core VM. They also include the IVI
VM with the warning presentation. That bench build item shows the warning on
the display and plays a sound. If a command's sequence count, check value, or
issue time fails, the adapter rejects it and applies nothing in its place. In
that case, the simulator keeps the last valid control. The adapter has no stop
response. REQ-DRIVING-038's success criterion runs the stop scenario with the
S-CORE path shut down. It requires that no driving command reaches the
actuation after the stop. A stop or neutral control applied by the adapter
would blur that run, and no requirement of this increment asks for one.

Two decisions of INC-DRIVING-001 carry over. The clock decision of 2026-11-08
sets CARLA 0.9.16 in synchronous mode with a 0.1 s fixed step, wall-clock pace,
and simulation-time issue times. The three-host decision of 2026-11-09 uses the
S-CORE host, simulator host, and guest host with KVM, joined to the guests by a
VXLAN segment. The warning request takes the chain that INC-DRIVING-001 ran
into the AAOS SDV, with a new message type that stays open until Phase 10.
REQ-DRIVING-042 allots 0.2 s from the warning request to each warning mode.
Phase 8 gives 0.1 s of that budget to the path and 0.1 s to the presentation.
The start of the sound on the guest is unmeasured, and the split is revisited
when it is measured.

On 2026-11-15, the owner chose a dedicated NVIDIA L4 GPU on the S-CORE host for
the candidate's networks. The Phase 8 readiness probe found the processor alone
too slow for the 0.1 s cycle. Therefore, the bench assumption that the
networks run on a processor alone does not hold. The candidate runs with the
CUDA provider that its own configuration sets. The probe also ran upstream's
simulator path with CARLA 0.9.16 as the bench assumed. Two items remain to be
shown before Phase 10. The first is linking the one S-CORE process with the
ONNX Runtime build for CUDA. The second is the candidate record reaching a
vehicle interface that subscribes after publication.

On the same day, the owner replaced CARLA 0.9.16 on Unreal Engine 4 with CARLA
1.0 on Unreal Engine 5.8 for the bench's simulator. The owner selected the build
that the readiness probe ran: commit `14ac3b1a50` on CARLA's branch `ue58-dev`,
two commits after tag `1.0`. That build comes from CARLA's weekly package of
2026-11-15, of which DE4SDV keeps a copy
([`upstream.md`](../../textual-notation-of-model/packages/features/driving/upstream.md)).
The probe ran its server in synchronous mode with the 0.1 s step at wall-clock
pace on one NVIDIA L4. It also ran the C++20 client library inside an S-CORE
process whose other code stays C++17. Upstream's camera rig sits on a vehicle
that CARLA 1.0 does not have, so the bench mounts the camera on another one.
The candidate itself has not yet driven on CARLA 1.0.

On 2026-11-17, the owner chose a fixed step of 0.05 s for the bench's
simulator. That step lets the bench render its recording view at 20 frames per
second. The front camera keeps one image per 0.1 s, every second step, so the
candidate still receives images 0.1 s apart. The actuation adapter's delay
limit is written as 0.1 s of simulation time instead of one step. On the same
day, the owner chose an NVIDIA RTX PRO 6000 for the simulator host. In a
readiness probe at the new step, the simulator ran the front camera and a
recording camera of 1920 by 1080 pixels. Under that load, one NVIDIA L4 did not
keep wall-clock pace, and the RTX PRO 6000 did. The owner also chose to record
the candidate's own visualization with each run. That visualization is
upstream's drawing of what the candidate perceives and plans over its camera
image. It is not the driver's display; it goes only into the bench's recording.
After the loop writes the command, it hands a copy to a DE4SDV visualization
recorder on a separate thread in the candidate's process. The recorder draws
the visualization and encodes it with the video encoder of the S-CORE host's
GPU. Upstream's drawing in the loop stays switched off. The recorder only
observes and carries no logical element, yet every build on the S-CORE path
carries it. Therefore, the candidate record holds it and every verdict names
it. A readiness probe measured the recorder's cost. With the recorder on, the
candidate gave its command about 2 ms later at the median and about 6 ms later
at the 99th percentile. That 99th-percentile delay was 0.8 ms over the bound that the
probe had set, and the candidate dropped no more images. The owner kept the
recorder in every run, so that each run's recording shows the run that is
judged, and every verdict states the delay.

The owner also chose to keep the collision warning on the application of the IVI
VM for this increment. The High Availability Renderer of Android SDV's display
safety was considered and not selected (`ALT-DRIVING-HARWARNING-001`). It draws
safety-relevant parts of the cluster display behind the steering wheel in a
separate guest, SDV Media. Android SDV's vehicle data has no collision signal,
and the renderer's reference application has no collision symbol or chime.
Selecting it would require DE4SDV to add all three and a bridge from SDV Core
to SDV Media.

On 2026-11-18, the owner chose how the actuation adapter counts received
commands: from the last received command whose check value holds. Therefore,
one lost or late command, or one whose corruption the check value detects, does
not make every later command fail its sequence count. The adapter checks the
check value, then the sequence count, then the issue time. Its reference count
is the highest sequence count among earlier commands of the run whose check
value holds. The reference count is 0 when the run starts, and the vehicle
interface counts from 1. A command whose check value fails is rejected as a
corruption and leaves the reference count as it is. A command whose count is
not greater than the reference count is rejected as a repetition and leaves the
reference count as it is. A command whose count is more than one greater
reveals a loss: it is rejected, and counting resumes from it. Consider a
command whose count is one greater than the reference count. If its issue time
is over 0.1 s of simulation time older than the newest world time, the adapter
rejects it as a delay. Otherwise, the adapter accepts it; either way, counting
continues from it. A late command or a repetition costs that one command. A
loss or a corruption that the check value detects costs the lost or corrupted
command and the next one, which reveals the gap. None of those failures makes
later valid commands fail. A corruption that the check value misses is none of
them, so the command counts as valid. If its sequence count is higher, that
count becomes the reference count. In that case, later valid commands up to
that count are rejected as repetitions (the check-value bound decision of
2026-11-21).

The adapter drives the simulated vehicle by CARLA's Ackermann control, matching
upstream's own simulator path. As that path does, it gives the simulator the
candidate's steering unchanged. The VSS steering angle of the driving command
is positive to the left, so the vehicle interface negates the candidate's
steering. The integration takes the candidate's steering in the sign of CARLA's
steer, which is positive to the right. `ASM-DRIVING-006` assumes that this sign
turns the vehicle back toward its lane centre. `ASM-DRIVING-005` assumes that
the simulated vehicle follows the commanded deceleration up to 5.0 m/s². A
calibration run before Phase 10 shows both. VSS types the items at the ports
only: the command's acceleration and steering angle, the speed and the warning
request. Eight signal mappings record each crossing into a software contract; a
mapping is no interoperability claim.

Two concerns of this phase are held by the parties they serve. System
architects and software developers hold the structure, and system architects
and verification engineers hold the logical-to-software mapping. Three views
answer those concerns and the two Physical concerns of Phase 1. They show the
structure as a tree, the mapping as a logical-to-software matrix, and the
S-CORE path as an interconnection of the S-CORE host. The functional-mapping
concern is framed on the matrix and on the path view, not by a matrix of
function by software element. The [ADAS/AD index](../../textual-notation-of-model/packages/shared-assets/adas-ad/VIEWS.md#driverassistancephysicalstructureview)
lists all three views.

`tests/test_driver_assistance_physical_software_realization.py` pins the
elements, their ports, the context realizations, the allocations, and the
dependencies. It also pins the signal mappings, the records Phase 8 settles, the
views, and this section.

## Variability and configuration (Phase 9)

[`driver_assistance_variability_configuration.sysml`](../../textual-notation-of-model/packages/features/driving/driver_assistance_variability_configuration.sysml)
answers which product of the line the driver-assistance system belongs to, and
with which selections. Phase 3 recorded VisionPilot as the feature candidate
`visionPilotDrivingStack` on 2026-11-14; Phase 9 makes it a feature of the SDV
product line.

- **The feature.** `visionPilot` joins the vehicle-application group of the
  feature model (`F-PLATFORM-VEHICLE-APPLICATION-VISIONPILOT`) with two
  requires constraints. C014 requires the camera and leaves LiDAR and radar
  selectable. C015 requires Linux on the main side, whose V4L2 interface the
  live camera source uses. It corresponds to the driving-stack variability that
  the governed scope defers. Its middleware pairing follows the form chosen for
  AutoE2E on 2026-11-06. It excludes `androidSDV`, `autosarAdaptive`, and
  `noMiddleware` because no derivation rule exists for those pairs. One
  derivation rule pairs it with Eclipse S-CORE to derive the adapter
  `visionPilotToSCORE`. An exclusion lifts when an adapter and its rule are
  added; a requires constraint on `eclipseSCORE` would freeze the bench
  architecture into the line.
- **The shared asset.** `sdv_platform_stack.sysml` gains the two variants that
  the binding and the rule target: `visionPilot : VisionPilotStack` and
  `visionPilotToSCORE : VisionPilotToSCOREAdapter`. The adapter is the DE4SDV
  S-CORE interface module of Phase 8, three modules of the candidate's process
  and no program of its own.
- **The configuration.** `driverAssistanceVisionPilotSCOREReference` selects
  VisionPilot, Eclipse S-CORE, Linux, and KVM on the main side, plus Android
  with the AAOS SDV middleware in the guest. It also selects the camera alone
  and the HMI display, as DRIVING-CONFIG-001 does with AutoE2E. It selects no
  pedestrian or bicycle detection. It selects adaptive cruise control and
  lane-keep assist: VisionPilot runs a speed-following and a lane-keeping
  function, which no case of this increment judges. No requirement of the
  increment names the display, so no requirement depends on `hmiDisplay`. The
  privileged PLE authority run of the pull request cuts the receipt, and the
  configurator generates the projection
  `DriverAssistanceVisionPilotSCOREReference` from it. By the model's reading
  of the correspondences, the configuration is **valid, and the governed scope
  does not admit it**. It realizes the S-CORE-integrated alternative, but the
  driving stack is deferred variability and adaptive cruise control and
  lane-keep assist lie outside the governed scope. The configuration also does
  not represent the common content (no Autoware, no LiDAR). The receipt records
  the verdict.
- **The configured product.** `DRIVING-CONFIG-002` pairs the projection with
  the Phase 8 realization of the driver-assistance system and binds nothing.
  Phase 8 kept the S-CORE path outside the Phase 0 boundary, so the S-CORE
  services sit on the host beside the realization. The platform stack is the
  only composer of the selected middleware; INC-DRIVING-001's realization
  composes its services and binds them. The derived adapter and the selected
  application are dependencies, not parts. The adapter is the three modules of
  the interface module, and the perception and planner modules run the
  application. The product does not compose the physical context. A test keeps
  the host and guest layers of that context typed by the definitions of the
  selected variants. The identity binds the SHA-256 of the receipt, and Phase
  10 evidence binds the identity. The definition specializes no member-product
  type: the member decision that amends ADR 0014 follows the runnable proof, as
  the system's admission gap asks.
- **The links of rule 5.** Until the configuration evaluator reads links of
  increment elements and the existing links have moved, rule 5 takes its
  dependency form (ADR 0027 decision 8). The links are declared with their
  clients: `assistanceSystemOnVisionPilotFeature` links the system of interest
  to `visionPilot` in the shared system. In the requirements package, one dependency
  each links REQ-DRIVING-038, REQ-DRIVING-039, REQ-DRIVING-042, and
  REQ-DRIVING-043 to `eclipseSCORE`. REQ-DRIVING-040, REQ-DRIVING-042, and
  REQ-DRIVING-043 also depend on `guestAndroidSDV`. Their term *warning
  request* asks the AAOS SDV for the warning, and the guest-middleware group
  has a none alternative. The requirements follow their subject to VisionPilot;
  each link adds a middleware that the statement names, directly or through a
  term. No check reads them:
  `tests/test_driver_assistance_variability_configuration.py` pins each link,
  and that no feature-model or configuration document names an element of the
  increment.

Two tree views answer the phase's questions. The Product Line Configuration
viewpoint shows the selections of the projection. The Product Model Assembly
viewpoint shows the product assembly with its two parts and the
configured-product usage. Their diagrams come from the licensed Syside run;
[`VIEWS.md`](../../textual-notation-of-model/packages/features/driving/VIEWS.md)
lists the views.

## Verification and evidence (Phase 10)

[`driver_assistance_verification_evidence.sysml`](../../textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml)
states how each requirement will be judged before any run, so that each verdict
is read against a case written first. The first slice held the cases only. The
second records the evidence of the judged session S1 ([Phase 10
evidence](#phase-10-evidence)). The evidence decisions of 2026-11-18 fix its
shape.

- **One case per requirement.** VC-DRIVING-036 to VC-DRIVING-044 verify
  REQ-DRIVING-036 to REQ-DRIVING-044. Each binds its requirement's subject to
  the driver-assistance realization in DRIVING-CONFIG-002 on the bench. Each
  checks the success criteria of its requirement and adds none. The bench
  refers to the configured product, owns nothing and is no product selection.
- **The runs.** Seven settings run twice with both runs counting, for fourteen
  runs in total. The target settings are SC-DRIVING-012 at 20, 42 and 60 km/h
  and SC-DRIVING-013 at 30 and 60 km/h. The no-reaction settings are
  SC-DRIVING-014 at 30 km/h and SC-DRIVING-015 at 40 km/h. A further run of
  SC-DRIVING-012, the stop run, stops the S-CORE path of the candidate, as
  REQ-DRIVING-038 and REQ-DRIVING-043 ask. Under the Phase 5 terms amended by
  the stop-run decision of 2026-11-18, it is neither a setting run nor a judged
  run. Only the stop clauses of those two requirements read it, in
  VC-DRIVING-038 and VC-DRIVING-043. The next slice chooses its approach speed.
  In the stop run, the candidate's process keeps running while the Launch
  Manager stops the path's carriers of the driving command and warning request.
  The next slice fixes which processes these are. The runs of SC-DRIVING-014
  and SC-DRIVING-015 lie outside the candidate's declared operating conditions
  and are reported apart.

| Case | Requirement | Runs it reads | Method |
|---|---|---|---|
| VC-DRIVING-036 | REQ-DRIVING-036, braking demand | the ten runs of SC-DRIVING-012 and SC-DRIVING-013 | test |
| VC-DRIVING-037 | REQ-DRIVING-037, impact speed | the ten runs of SC-DRIVING-012 and SC-DRIVING-013 | test |
| VC-DRIVING-038 | REQ-DRIVING-038, driving command only over S-CORE | the fourteen runs and the stop run, for the stop clause | test |
| VC-DRIVING-039 | REQ-DRIVING-039, detectable driving command | no run: the Phase 8 realization | analysis |
| VC-DRIVING-040 | REQ-DRIVING-040, no warning request without an imminent collision | the fourteen runs | test |
| VC-DRIVING-041 | REQ-DRIVING-041, no emergency braking without an imminent collision | the fourteen runs | test |
| VC-DRIVING-042 | REQ-DRIVING-042, warning request 1.0 s before the emergency braking | the ten runs of SC-DRIVING-012 and SC-DRIVING-013 | test |
| VC-DRIVING-043 | REQ-DRIVING-043, warning request only over S-CORE | the ten runs and the stop run, for the stop clause | test |
| VC-DRIVING-044 | REQ-DRIVING-044, candidate identity record | the fourteen runs | test |

- **Outcome and verdict.** The increment's own `AssistanceEvidenceOutcome` has
  the six literals of INC-DRIVING-001's vocabulary.
  `MapAssistanceEvidenceOutcomeToVerdict` maps the two pass outcomes to pass,
  `failObservedBehavior` to fail, `errorEvidence` to error and the rest to
  inconclusive. Missing or partial evidence, and a setting whose runs are not
  judged, is inconclusive, never pass. In cases that read every run, a missing
  run or a run with a dropped image within the run is inconclusive too. For
  those cases, the judged window is the whole run.
- **One evidence record per run.** Every case that reads a run reads its
  `RetainedAssistanceRunEvidence`. It holds DRIVING-CONFIG-002, the receipt
  digest, the model revision, and the REQ-DRIVING-044 candidate identity
  record. It records the build (VisionPilot at 014e0e7a with the DE4SDV S-CORE
  interface and the visualization recorder) and the recorder's stated delay.
  That delay was measured on an S-CORE host with an NVIDIA L4; a run on another
  host states its own. It also holds the S-CORE platform and SOME/IP gateway
  pins, the simulator build, the scenario, the setting, and the simulated
  configuration. That configuration covers the vehicles, the map and road, the
  weather, the 0.05 s step in synchronous mode, and the camera rig. It records
  the simulation-clock and wall-clock spans (kept apart) and the three hosts
  with the S-CORE host's GPU and the guest images. Finally, it holds the
  warning-request message type and the criteria record with the revision of the
  evaluators that read it. The analysis of REQ-DRIVING-039 keeps its own
  record, `RetainedCommandFormAnalysis`.
- **Claims before evidence.** Five claims, one for each Phase 1 concern whose
  question the cases answer, each with an argument that cites its cases.
  `vehicleTargetCriteriaConcern` has no claim: the requirement table of Phase 5
  answers it, and no run does. Twelve counter-claims link the limits of the
  results to the assumptions, concerns and gaps. They cover the simulated configuration,
  rendered camera images, and runs outside declared conditions. They also cover
  no compliance or approval and nothing about UNECE R152 (tied also to
  `gapVehicleTargetCriteria`). Further counter-claims cover no independent
  emergency path, the build with unmerged upstream changes, and the warning
  modes observed by planned review SC-DRIVING-018. They also cover no
  membership, no upstream endorsement or rights clearance, and no tuning until
  a case passes. The last two cover no evidence from the reused bench's earlier
  results and the open test environment. The claims, arguments and
  counter-claims specialize the kernel's assurance kinds; nothing is satisfied.
- **The test environment** is GAP-DRIVING-014, which continued the Phase 8
  readiness items until the probes ran. S1 leaves their statuses as follows
  (the environment decision of 2026-11-21). The link with the ONNX Runtime
  build for CUDA in the S-CORE process is shown. A second C++ standard library
  in that process is settled by the build that ran. The candidate record
  reaching a late subscriber, the candidate on CARLA 1.0, and the typed
  warning-request message on the guests are all shown. The calibration runs of
  ASM-DRIVING-005 and ASM-DRIVING-006 came before the first judged run. The
  S-CORE build's cycle on the host's own GPU is answered "no". Each of the 14
  runs (SC-DRIVING-012 to SC-DRIVING-015) drops 23 or 24 camera images in the
  first 5 s after its first image. Each also drops 2 to 6 images in the last
  0.6 s of its image stream, after the run's end. Between those periods, each
  run drops 0 to 3 isolated images. The stop run drops 24 images in its first 5
  s and 8 in the last 0.8 s of its image stream. That stream goes on about 0.8
  s after the stop instant, until the S-CORE side stops. The steering
  calibration run drops 34 images in its first 5 s, 3 at the end of its image
  stream, and 6 isolated. No cause is shown. The warm start of D-S1-1 ran
  before the attach in every run, taking 678.3 to 706.8 ms. It did not keep the
  first 5 s free of dropped images. Capturing the start of the sound on the IVI
  guest is open, because the guest records hold no start of the sound. Showing
  the draft and results to the VisionPilot maintainers is open and not done;
  the owner approves any text first. Item B1 is open for the next session: the
  second runs of SC-DRIVING-013 end after 62 ticks at the speed of the target.
  Item B3 is open as an evaluator item. The case evaluators read the guidance
  of SC-DRIVING-014 and SC-DRIVING-015 one level above where the setting record
  holds it. B3 will be fixed test-first in the case evaluators and judged again
  on the fetched records. The gap stays a record; the baseline of Phase 11
  defers it to a later increment. Each probe runs only on the owner's word.
- **No validation case.** The validation of the needs stays planned in
  Phase 4 (SC-DRIVING-016 to SC-DRIVING-019).

One tree view of the Argumentation Assurance viewpoint answers the phase's
question. It shows the claims with their arguments and cited cases, the
evidence records, the counter-claims with their tied records, and the gaps. It
frames `candidateVerdictConcern` beside the phase's own concern. Its diagram
comes from the licensed Syside run;
[`VIEWS.md`](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md#driverassistanceassuranceview)
lists the verification views.

### Phase 10 evidence

The evidence of record is the judged session S1, session 20261121T014447Z of
the bench at commit 508649ba, run with all three hosts. It covers the 14 runs
of SC-DRIVING-012 to SC-DRIVING-015 (6 of them judged runs; SC-DRIVING-014 and
SC-DRIVING-015 have no judged-run term). It also covers the run that stops the
path and the calibration runs before the first judged run. Its small records
and the identities of everything it leaves outside Git are in the
[S1 evidence directory](../../implementation/driver-assistance-bench/evidence/s1-20261121T014447Z/README.md).
That directory's README carries the verdict table, generated from the verdict
files. A verdict of S1 is a verdict of the pinned candidate on this bench in
simulation, and no statement about compliance or on-road behavior.

- **Session identity.** The [session reader](../../implementation/driver-assistance-bench/session/README.md)
  checks the model at the bench commit.
  It requires one source for the evidence binding and recorder delay, even when two files agree.
  Moving the verification model does not change the source or verdict of S1.
- **Generated, not written.** `tools/generate_driver_assistance_evidence_text.py`
  writes the fifteen run records, the REQ-DRIVING-039 analysis record, and each
  case doc's opening status from the evidence directory. For `executionEnvironmentIdentity`,
  `rawObservationArtifact` and `benchRecordingArtifact`, follow the pointer after
  `records.json#` in the session's `records.json`. For each decoded field value,
  check the SHA-256 of `value.encode("utf-8")`, not the file it names. Substituting those values restores
  the original S1 records byte for byte, not the surrounding model.
  The environment and the links to the counter-claims have changed.
  When the evaluators or
  desk records change, `tools/refresh_driver_assistance_s1_evidence.py`
  refreshes the directory and model in one command. The baseline verdict table
  and the `verificationStatus` of the nine requirements are written by hand.
  The verdicts and figures of the baseline decision and gap records are also
  written by hand. Tests derive each verdict and status from `verdicts.json`
  and `analysis_039.generator.json`. They also pin each figure from an
  evidence-directory file to that file.
- **Of record, on one condition.** If the bench files run on a host are
  byte-identical to those that the bench pull request merges, S1 is the
  evidence of record. The evidence README gives the check (the
  evidence-of-record decision of 2026-11-21).
- **The drop rule stands.** By the rule of Phase 8, no run whose judged window
  holds a dropped camera image is judged. For the cases over every run, that
  window is the whole run. The evaluators' readings with the rule set aside are
  diagnosis only, never a verdict (the drop-rule decision of 2026-11-21).
- **The deceleration calibration.** The condition on ASM-DRIVING-005 bears on a
  pass of VC-DRIVING-036 and VC-DRIVING-037, not on their fail in S1. It
  concerns how the simulated vehicle achieves a commanded deceleration. No run
  of SC-DRIVING-012 holds a commanded deceleration stronger than 0.533 m/s².
  Even if fully achieved, each run's commanded decelerations would have lowered
  speed before contact by at most 2.4 km/h. Therefore, the condition does not
  bear on these fails (the deceleration calibration decision of 2026-11-21).
- **The statuses.** The verification status records the verification process,
  never its verdict (the status decision of 2026-11-21). It is
  `VVStatus::Completed` for REQ-DRIVING-036, REQ-DRIVING-037, REQ-DRIVING-039
  and REQ-DRIVING-042. It is `VVStatus::CompletedUnsuccessful` for
  REQ-DRIVING-038, REQ-DRIVING-040, REQ-DRIVING-041, REQ-DRIVING-043 and
  REQ-DRIVING-044.
- **The analysis of REQ-DRIVING-039** is an independent desk record, bounded as
  its record states. A loss is recognized only when a later command arrives,
  and a delay of up to 0.1 s of simulation time goes unrecognized. A corruption
  is recognized only as far as the check value does. The Phase 8 realization
  now says what a corruption that the check value misses does (the check-value
  bound decision of 2026-11-21).
- **The test environment** after S1 is GAP-DRIVING-014, as recorded by the
  environment decision of 2026-11-21. It stays a record, and the baseline of
  Phase 11 defers it to a later increment.

## Baseline (Phase 11)

The original framing records `driverAssistanceBaselineDecision` (BL-DRIVING-002-P11),
and each of the 11 gap records states the disposition the baseline gives it.
The original view shows the decision beside the framing decision it answers.

- **Accepted: the integration as built.** The model of phases 0 to 10 and the
  bench under `implementation/driver-assistance-bench/`. VisionPilot at
  014e0e7a, built with the DE4SDV S-CORE interface and visualization recorder,
  runs as an Eclipse S-CORE application started and supervised by Launch
  Manager. The framing decision asked how the candidate goes forward. By the
  decision of 2026-11-21, the baseline keeps it as a candidate. It needs the
  additions named below before it can be the AEBS of a member product.
- **Evidence and verdicts.** By the decision of 2026-11-21, the evidence is
  judged session S1 (session 20261121T014447Z at bench commit 508649ba) and its
  records. S1 ran on 2026-11-21 on the three hosts with the run that stops the
  path. It covers the 14 runs of SC-DRIVING-012 to SC-DRIVING-015 (6 of them
  judged runs; SC-DRIVING-014 and SC-DRIVING-015 have no judged-run term).
  Acceptance holds on one condition: the bench files that ran are
  byte-identical to those that the second slice of phase 10 merges. The
  evidence README of that slice states that check. One verdict for each case,
  in the table below; each verdict is of the pinned candidate on this bench, in
  simulation. The runs of SC-DRIVING-014 and SC-DRIVING-015 lie outside the
  candidate's declared operating conditions and are reported apart. No run of
  either gives a verdict. VC-DRIVING-038, VC-DRIVING-040, VC-DRIVING-041, and
  VC-DRIVING-044 read them, judge over the whole run, and are inconclusive by
  the rule on dropped images. A fail is a recorded result, and no scenario,
  criterion or setting is changed for it. By the decision of 2026-11-21, three
  additions are named from the failing requirements and gaps; this increment
  builds none of them. The first addition is a warning and emergency braking
  for a stationary vehicle ahead in its lane. The second is a camera path that
  keeps every image from a run's first image on, so criteria over every run can
  be judged. VC-DRIVING-040 and VC-DRIVING-041 on SC-DRIVING-014 and
  SC-DRIVING-015 are an exception: they also need the case-evaluator fix that
  GAP-DRIVING-014 names as B3. The third addition addresses the stop clauses of
  VC-DRIVING-038 and VC-DRIVING-043. It needs either a judged window ending at
  the stop instant or a camera input that stops with the candidate. After the
  stop, the interface drops the images that the candidate no longer takes.
- **Known limits: accepted, still open.** `gapCandidateBehaviorUnverified`: S1
  gives the first closed-loop results of record of the candidate on the DE4SDV
  bench. Every verdict applies to the build with the DE4SDV S-CORE interface
  and visualization recorder, changes that upstream has not merged.
  `gapDeclaredOperatingConditions`: the runs outside the declared conditions
  are reported apart, and none of them gives a verdict.
- **Deferred to a later increment.** `gapVehicleTargetCriteria`: taking the
  criteria of Phase 5 into the obligations of the product line.
  `gapNoSeparateEmergencyFunction`: whether the candidate's braking, which
  leaves in its one driving command, can stand for the common capability, for
  the member decision. `gapWarningOutput` and `gapScoreIntegration`: the take-up
  upstream of the warning hand-off and of the S-CORE interface module.
  `gapCameraImageAndGeometry`: S1 does not show whether target detection at
  required distances or simulated-camera calibration explains the fails.
  `gapCandidateAdmission`: the member decision that amends ADR 0014.
  `gapUpstreamContactAndRights`: at the baseline the maintainers have not seen
  the results or the draft; no endorsement, no rights clearance.
  `gapDriverHmiInProductLine`: the display in the governed scope and the
  acoustic warning. GAP-DRIVING-014: the readiness items that S1 leaves open.
  First is the candidate's cycle on the S-CORE host GPU. On that GPU, each of
  the 14 runs drops 23 or 24 camera images in the first 5 s after its first
  image. Those SC-DRIVING-012 to SC-DRIVING-015 runs also drop up to 2 more
  images inside the run, with no cause shown. Second is what S1 does not show
  of the start of the sound on the IVI guest. Third is showing the results to
  the VisionPilot maintainers. Fourth is bench item B1 for the next session:
  the second runs of SC-DRIVING-013 end after 62 ticks at the target's speed.
  Fifth is bench item B3: the case evaluators read the guidance of
  SC-DRIVING-014 and SC-DRIVING-015 one level above where the setting record
  holds it.
- **Withdrawn.** None.

| Case | Verdict | What S1 shows |
| --- | --- | --- |
| VC-DRIVING-036 | fail | In the five judged runs of SC-DRIVING-012, the candidate commands no deceleration stronger than 0.46 m/s². Contact comes at 19.7, 40.6, 40.6, 58.6 and 58.6 km/h. |
| VC-DRIVING-037 | fail | The same runs: the impact speeds are 19.7, 40.6, 40.6, 58.6 and 58.6 km/h. |
| VC-DRIVING-038 | inconclusive | No run is judged by the rule on dropped images. Its stop clause is inconclusive by the same rule: 32 dropped images fall inside its judged window (2855.010 s to 2897.010 s). The stop came at about 2870.36 s, so 26.65 s of ticks follow it. |
| VC-DRIVING-039 | pass | A desk analysis of the realization shows that a loss appears only when a later command arrives. A delay of up to 0.1 s of simulation time goes unseen. |
| VC-DRIVING-040 | inconclusive | No run is judged by the rule on dropped images. |
| VC-DRIVING-041 | inconclusive | No run is judged by the rule on dropped images. |
| VC-DRIVING-042 | fail | In the five judged runs of SC-DRIVING-012 the candidate starts no warning request. |
| VC-DRIVING-043 | inconclusive | No run is judged by the rule on dropped images. |
| VC-DRIVING-044 | inconclusive | No run is judged by the rule on dropped images. |

Of SC-DRIVING-012 the second run at 20 km/h is not judged (its center line 0.245
m from the target's, the limit is 0.2 m). Of SC-DRIVING-013, the first run at
30 km/h is judged and meets the criteria of VC-DRIVING-036, VC-DRIVING-037, and
VC-DRIVING-042. The other three runs have no functional part and are not
judged. Each of the 14 runs and the stop run drops 23 or 24 camera images in
the first 5 s after its first image. For the five inconclusive cases, the
judged window is the whole run. Read with that rule set aside, for diagnosis
only and as no verdict, VC-DRIVING-038 and VC-DRIVING-044 meet their criteria
in all 14 runs. Under that same diagnosis-only reading, VC-DRIVING-040,
VC-DRIVING-041, and VC-DRIVING-043 meet their criteria in the runs of
SC-DRIVING-012 and SC-DRIVING-013.

No safety, on-road, compliance, type-approval, certification or membership
claim follows from the baseline. A criterion met in simulation holds for the
simulated configuration only.

## Current gaps and evidence limits

Each point quotes the current system model. See the original framing for
questions before S1 and the [upstream record](../../textual-notation-of-model/packages/features/driving/upstream.md)
for the contact history.

- **Vehicle-target criteria for the common AEBS**
  (`gapVehicleTargetCriteria`). The common AEBS still lacks quantified
  obligations for detection, warning timing and modality, braking demand and
  non-activation for a vehicle target. Simulation cannot establish
  observability or compliance on a real vehicle.
- **Independence of emergency braking**
  (`gapNoSeparateEmergencyFunction`). The candidate derives its warning and
  emergency braking from the speed planner's acceleration. It sends one
  driving command. It has no independent protected emergency command path
  (counterClaimNoIndependentEmergencyPath). Whether this braking can serve
  the common capability remains open.
- **Warning delivery**
  (`gapWarningOutput`). At the inspected revision the vehicle interface
  carries steering and acceleration but no warning. The application's own
  visualization and log cannot warn the driver through AAOS SDV. The
  modified build adds a hand-off (phase8WarningOutputPlaced). The upstream
  revision lacks this output.
- **No result for the unmodified application**
  (`gapCandidateBehaviorUnverified`). S1 covers the modified build only. Its
  verdicts apply to VisionPilot 014e0e7a with the DE4SDV S-CORE interface
  and visualization recorder (counterClaimBuildWithUnmergedChanges).
- **Eclipse S-CORE binding**
  (`gapScoreIntegration`). The modified application runs under the Eclipse
  S-CORE Launch Manager. The DE4SDV interface carries its driving command
  and warning request at the process boundary
  (phase8ScoreIntegrationPlaced). The inspected upstream revision lacks this
  binding.
- **Simulated images**
  (`gapCameraImageAndGeometry`). The network's training images differ from
  the rendered images. Distance estimation depends on calibration. S1 does
  not identify whether detection range or calibration explains the failures
  of VC-DRIVING-036, VC-DRIVING-037 and VC-DRIVING-042.
- **Two scenarios outside the declared conditions**
  (`gapDeclaredOperatingConditions`). Classify the scenarios by road,
  weather and speed only. SC-DRIVING-012 and SC-DRIVING-013 use
  highway-type roads in fair weather within those limits. The tight curve
  with guard pipes and the turn at a corner in SC-DRIVING-014 and
  SC-DRIVING-015 lie outside them. Report the two groups separately. The
  tests do not establish human supervision or assess driver monitoring.
- **No admission**
  (`gapCandidateAdmission`). The VisionPilot reference is valid but outside
  the planned portfolio. It selects no Autoware and no LiDAR. Selecting
  S-CORE Integrated and the display does not make the reference a planned
  member.
- **Upstream contact and rights clearance**
  (`gapUpstreamContactAndRights`). No upstream endorsement or rights
  clearance exists. The code licence does not clear the network weights or
  their training data. The repository holds no review of those terms.
- **The HMI display's place in the product line**
  (`gapDriverHmiInProductLine`). ADR 0026 makes the HMI display common to
  every planned member. Its realization depends on the member's integration
  mode. The standalone member selects the display without an AAOS SDV guest.
  The two integrated members select the display in the AAOS SDV guest. The
  feature hmiDisplay remains optional outside the planned portfolio. Whether
  the acoustic warning is common remains open.

The gaps refer to the
[AEBS requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml)
and to the
[governed scope](../architecture-decisions/0014-ratify-initial-aebs-product-line-scope.md).

## Boundaries

The candidate driver-assistance system is a proposed **System 1** subject. Two
parts of **System 1** are outside its boundary, and neither is an enabler.
First is the Eclipse S-CORE path that carries its driving command to the
actuation and its warning request to the AAOS SDV. Second is the AAOS SDV,
which gives the driver the collision warning on its display and as a sound.
CARLA, the cloud hosts, the scenario runner, and the evaluators are **System
2** enablers, not vehicle features. The display and sound capture and the
recordings are also enablers, not vehicle features. The capture observes the
AAOS SDV and is no part of it.

A criterion that is derived from the regulation and met in simulation holds
for the simulated configuration only. It is no statement about compliance or
type approval.

### When the application stops reporting a car ahead

The [road encounter](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_following_operational_context.sysml)
starts while the vehicle slows and the application still reports the car.
Compare each row with and without a prior emergency brake request.

| What the lead car does | What a missing report cannot establish |
| --- | --- |
| Stays in the path | That the obstruction has gone. |
| Moves away along the lane | That there is enough space to continue. |
| Moves and stops again | That an earlier opening still exists. |

The [offline review](../../textual-notation-of-model/packages/shared-assets/verification/aebs_input_review_operational_context.sysml)
asks a different question. Could the application access a particular observation
when it read its input? For example, a replacement can arrive after the scheduled
time but before the read. If both orders fit the records and change the answer,
the engineer cannot tell. Incomplete evidence is a separate problem.

Neither story changes the earlier scenarios or grants authority to resume driving.
The vehicle team still owns command coordination (`GAP-VEHICLE-001`).
Check startup before the first closed-loop command separately from driver assistance.

## Next obligation and execution limits

The increment ended at its baseline decision. Use the Method Check of the
reviewed pull request to see the state of the model-content gates. That check
is not proof that earlier engineering work is complete. Phase 10 holds the
cases that `verificationCaseVerifiesRequirement` and
`requirementVerifiedByVerificationCase` read. A later increment takes up what
the baseline deferred. Those items are the member decision amending ADR 0014
and upstream take-up of the warning hand-off and S-CORE interface module. They
also include clearances and the product line's vehicle-target criteria. Claim
no runtime gate from the baseline.

Involve the upstream maintainers before deep adoption, and show them a result
about their project before it is published. Before a paid cloud run, refresh
the regional price, capacity, and available credit, and obtain the owner's
authorization for the campaign. Before running, also verify a bounded shutdown
with the evidence exported first. Starting this increment launches no compute
and authorizes no spend.

## Check the framing change

Run `sysand sync`, `python scripts/check_repo.py`, and
`python scripts/smoke_test.py`. Then run
`python -m pytest tests/test_driver_assistance_framing.py
tests/test_driver_assistance_operational_context.py
tests/test_driver_assistance_capability_classification.py
tests/test_driver_assistance_needs_requirements.py
tests/test_driver_assistance_requirements.py
tests/test_driver_assistance_functional_architecture.py
tests/test_driver_assistance_logical_architecture.py
tests/test_driver_assistance_physical_software_realization.py
tests/test_driver_assistance_variability_configuration.py
tests/test_driver_assistance_verification_evidence.py
tests/test_driver_assistance_s1_evidence_directory.py
tests/test_refresh_driver_assistance_s1_evidence.py
tests/test_generate_driver_assistance_evidence_text.py
tests/test_ple_authority_model.py tests/test_ple_authority_receipts.py
tests/test_trace_allocation_completeness.py -q`. These are
repository and lexical checks, not SysML semantic validation and not runtime
verification. Use `python scripts/validate_sysml.py` where a licensed
validator is available, or request the maintainer-run **Privileged Syside
Validation** on the reviewed head. Generate the drawings with Syside on the
same revision before using them for review.

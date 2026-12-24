# HMI display increment

By the owner's decision of 2026-11-13
([ADR 0026](../architecture-decisions/0026-hmi-display-in-every-member-product.md)),
every member product of the line is to get an HMI display. What that display
shows is still open. A driver who lets a driving application steer and brake
can see on such a display what the application perceives. The same display
gives the speed and the collision warning. AAOS SDV has a renderer for elements
that have to be present quickly after a cold boot and while Android is
unavailable. On 2026-11-17, the owner decided to use that renderer for the
speed and the warning. This increment asks whether the HMI display of the
VisionPilot configuration can do both, and holds what it shows against what the
application gives.

**Status: proposal.** It covers Phase 0 framing, Phase 1 concerns, Phase 2
operational context, Phase 3 capability classification, Phase 4 stakeholder
needs, and Phase 5 requirements. It also covers Phase 6 functional
architecture, Phase 7 logical architecture, Phase 8 physical and software
realization, and Phase 9 variability and configuration. It includes the first
slice of Phase 10 verification and evidence. No implementation, run, result,
product-line admission or compliance is claimed.

The model defers five gaps. Three concern scene currency (`GAP-HMI-001`),
the bench speed feed (`GAP-HMI-002`) and drawing tolerance (`GAP-HMI-003`).
The other two concern the verification environment (`GAP-HMI-005`) and metric
speed display (`GAP-HMI-006`). All five remain open. No case has started.

`HMI-CONFIG-001` binds the display's operating system and hypervisor to the
selected stack. It does not assign the display software to the
[vehicle's central computer](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml).
The display still models its own host role. A product model must preserve
the display paths before it can replace this configuration.

## Authoritative frame

- [SysML framing model](../../textual-notation-of-model/packages/features/hmi/hmi_display_framing.sysml):
  `INC-HMI-001`, its engineering question, charter, scope, assumptions,
  open gaps and Phase 1 concerns.
- [SysML operational context](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_operational_context.sysml):
  the Phase 2 context of the HMI display and its story of seven scenarios.
- [SysML capability classification](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_capability_classification.sysml):
  the Phase 3 classification of the display's content, which records no
  feature-model delta.
- [SysML stakeholder needs](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml):
  the Phase 4 needs of the HMI display and their planned reviews.
- [SysML requirements](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml):
  the Phase 5 requirements of the HMI display.
- [SysML functional architecture](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_functional_architecture.sysml):
  the Phase 6 functional architecture of the HMI display.
- [SysML logical architecture](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_logical_architecture.sysml):
  the Phase 7 logical architecture of the HMI display.
- [SysML physical and software realization](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml):
  the Phase 8 physical and software realization of the HMI display.
- [SysML variability and configuration](../../textual-notation-of-model/packages/features/hmi/hmi_display_variability_configuration.sysml):
  the Phase 9 configured product of the HMI display.
- [SysML verification and evidence](../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml):
  the Phase 10 cases, the evidence record of a run and the claim, none
  started.
- [Syside framing review view](../../textual-notation-of-model/packages/features/hmi/VIEWS.md):
  the generated model review artifact, not a runtime architecture claim.
- [Syside design views](../../textual-notation-of-model/packages/shared-assets/hmi/VIEWS.md):
  the views for Phases 2 through 8. The charter and Phase 9 configuration
  stay with the framing. Moving the design does not implement a member display.
- [Upstream provenance](../../textual-notation-of-model/packages/features/hmi/upstream.md)
  of the high availability renderer and of the scene of VisionPilot, and the
  [questions for the maintainers](../../textual-notation-of-model/packages/features/hmi/upstream.md#questions-requiring-upstream-engagement).

Orkun Yilmaz owns the increment. One identity covers phases 0 to 11.
Closed-loop verification belongs to Phase 10 of this increment. A readiness
probe comes before the architecture rests on what it tests.

The increment builds on the
[driver-assistance increment](driver-assistance-increment.md): its bench, its
scenarios, its candidate application and its warning request. It takes the
warning request as that increment defines it and changes none of its criteria
or verdicts.

## The engineering question

> In the VisionPilot configuration, the candidate application perceives its
> lane, the path it fits to its lane, and the objects it detects. The high
> availability renderer of AAOS SDV in an SDV Media VM draws the speed and the
> collision warning, and sounds the warning. This question asks what the HMI
> display shows the driver, including while Android in the IVI VM hangs, boots
> or restarts. Can the display show that scene, and keep the speed and the
> warning, or the fact that the warning is unavailable, apparent and correct? A
> verdict for each requirement and scenario answers this, holding what the
> display shows against what the candidate gives and when. A recording of a
> display that looks right does not.

The increment supports one decision. It asks which content of the display
becomes common to member products and which derives from a member's driving
application. Where a member has an AAOS SDV guest, the decision also covers who
draws that common content. The choices are the high availability renderer or an
app in the IVI VM. A fail is a result to record. It is no reason to change a
scenario or a criterion until the display passes.

## What the increment judges

| In scope | Out of scope |
|---|---|
| The scene as the candidate builds it from its own perception. It includes the candidate's lane, the path it fits to that lane, and the objects it detects. It also includes the closest object in its path with the distance that its fusion gives. | Objects that the candidate does not give: the simulator's own record of the scene, and any estimate of objects that the display would make itself. |
| The vehicle speed that the candidate is given. | How well the candidate perceives: whether it finds an object, and how far its positions and its distances are from the simulator's. The display shows what the candidate gives, right or wrong. |
| The collision warning on the display and as a sound when the candidate's warning request asks for it. It applies within the time that the driver-assistance increment allots from the request to each mode. | The scenes of other driving applications, those of the Autoware-based members and of the closed-loop driving increment among them. Adapters that would bring those scenes to the display are also out of scope. |
| Which elements the high availability renderer in an SDV Media VM draws and which an app in the IVI VM draws. It also covers the paths that bring their inputs from the SDV Core VM. | Driver interaction: engagement, override, driving modes and controls on the display. |
| What the display shows while the app that draws the scene hangs or ends. It also covers what the display shows while Android in the IVI VM hangs, boots or restarts. In each case, that is the speed and the warning, or the fact that the warning is unavailable. | Gear, set speed, speed limit and the other telltales, unless a need of Phase 4 asks for one; media, navigation, maps, telephony and camera views. |
| What the display shows when an input is late or missing, so that no element is shown as current when it is not. | How a driver perceives and reads the display, with glance time, comprehension and distraction, and the display's visual design. |
| A pass or a fail for each requirement and scenario, bound to the candidate revision, the display build and the configuration that ran. | Changing what the candidate perceives, plans, requests or commands, its camera geometry included, and the criteria and the verdicts of the driver-assistance increment. |
| | The display of a member product without an AAOS SDV guest, the Linux-side display of the standalone member among them. |
| | On-road operation, production readiness, a safety approval of the display or of the renderer's monitor, compliance, type approval or certification. |

The scope is one configuration and at most ten requirements. Phase 5 derives
those requirements from the needs of Phase 4. It also derives them from the
product line's
[AEBS requirements](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml)
on the collision warning and on the indication of the AEBS status.

## Concerns (Phase 1)

A verdict is only useful if it answers the questions of the people who rely on
it. Phase 1 names those questions: one concern per question of the in-scope
items, held by the parties whose interest it states. The driver, a vehicle
occupant, holds the operational concern beside the engineering roles. Each
concern is typed by the SAF concern that asks its question, except the
product-line question, which uses the method's classification concern. Each
concern's text names the view of a later phase that answers it, except the
product-line question. Phase 3 records no characteristic and has no view. The
framing viewpoint frames all nine, and a view of a later phase that answers a
concern frames it as well.

- **What the driver sees:** `hmiDriverSupervisionConcern`. What the driving
  application perceives beside the speed: its lane, the path it fits to that
  lane, and the objects it detects. It also covers the collision warning on the
  display and as a sound. It also covers the speed and the warning, or the fact
  that the warning is unavailable. That holds also while Android in the IVI VM
  hangs, boots or restarts. No human-factors, safety or on-road claim follows
  from it. Operational capability; vehicle occupants. Answered by the
  operational story of Phase 2.
- **What the display takes in:** `hmiDisplayInputsConcern`. The items that
  cross into the display are each taken as their source gives them. First: the
  candidate's lane, its path, and its detections with their level relative to
  the path. Also: the closest object with its fused distance and speed, the
  vehicle speed, and the candidate's warning request. The display takes no
  object that the candidate does not give: neither the simulator's own record
  of the scene nor an estimate of its own. System context exchange; systems
  engineers and safety experts. Answered by the system process of Phase 6.
- **Common or derived content:** `hmiContentVarianceConcern`. Which content of
  the display is common to the member products and which derives from a
  member's driving application. The scenes of the other driving applications
  are out of scope. Product-line capability classification; product-line
  engineers. The framing view frames it. Phase 3 gives each content item its
  reason in its classification and records no characteristic. The increment
  adds no characteristic that tells the member products apart, so Phase 3 has
  no view. Which content becomes common is for the lifecycle decision.
- **The warning's sequence:** `hmiWarningSequenceConcern`. The sequence from
  the warning request to the warning on the display and to its sound,
  independent of the elements that realize it. It includes the time of each
  step within the time that the driver-assistance increment allots. The warning
  request is taken as the driver-assistance increment defines it. System
  process; safety experts and systems engineers. Answered by the system process
  of Phase 6.
- **Late and missing content:** `hmiContentCurrencyConcern`. The states of each
  element, current, late or missing, and of the warning, unavailable, and what
  the display shows in each. No element is shown as current when it is not:
  late data is never shown as live. System state; safety experts and
  verification engineers. Answered by the system state of Phase 6.
- **Outages of the scene's drawing:** `hmiAndroidOutageConcern`. The sequence
  starts when the drawing of the scene hangs or ends, or when the environment
  that hosts it hangs, boots or restarts. It covers detection of that outage
  and what the display shows then: the speed and the warning, or the fact that
  the warning is unavailable. Phase 6 treats each outage as an event of an
  element inside the display's boundary. It rests on N-AEBS-008 and
  REQ-AEBS-013. No safety argument follows from it. System process; safety
  experts and systems engineers. Answered by the system process of Phase 6.
- **Which renderer draws what:** `hmiRendererAllocationConcern`. The high
  availability renderer draws the speed, the warning and its sound, and an app
  in the IVI VM the scene. The split rests on what the driver sees while
  Android in the IVI VM hangs, boots or restarts. It does not rest on an end of
  the app that draws the scene. Drawing an element with the renderer is no
  safety approval of that element. Physical functional mapping; product-line
  engineers and safety experts. Answered by the physical-logical mapping of
  Phase 8.
- **The paths to the renderers:** `hmiRendererPathConcern`. Which elements
  exchange each input from the SDV Core VM to the renderer in the SDV Media VM
  and the app in the IVI VM. It also covers how that app tells the renderer
  that Android is alive. Physical internal exchange; system architects and
  systems engineers. Answered by the view of the claimed path in Phase 8.
- **Verdicts:** `hmiDisplayVerdictConcern`. A pass or a fail for each
  requirement and scenario, bound to the candidate revision, the display build
  and the configuration that ran. A recording of a display that looks right is
  no verdict. Argumentation assurance; product-line engineers and verification
  engineers. Answered by the argumentation assurance view of Phase 10.

The Phase 1 gates check that each concern has native stakeholders and a frame,
and that one concern is not the boundary concern. They do not judge whether
the stakeholder, risk and viewpoint coverage is adequate; review does.

## Operational context and story (Phase 2)

Phase 2 draws the boundary that Phase 0 states and does not move it. One
operational context holds the HMI display as a black box. That black box covers
what the display shows and where, plus the app in the IVI VM that draws the
scene. It also covers the high availability renderer in an SDV Media VM and the
paths from the SDV Core VM to both. Around it sit four external elements. The
candidate application of the driver-assistance increment gives its scene and
its warning request. The Eclipse S-CORE path carries the warning request, the
vehicle gives its speed, and the driver only receives. Nothing flows back to
the candidate. The road, the vehicle targets and the simulator reach the
display only as the candidate perceives them, so the context draws no part for
them. The AAOS SDV guest lies across the boundary, so the context draws no part
for it either. An outage of Android in the IVI VM is an event inside the black
box. CARLA, the cloud hosts, the scenario runner, and the means that make
Android in the IVI VM hang, end and restart stay in
`hmiDisplayVerificationEnvironment`. The record of what the candidate gives,
the captures, the evaluators and the recordings also stay in
`hmiDisplayVerificationEnvironment`.

The context reuses the elements of the driver-assistance increment by
reference. It imports `DriverAssistanceSystem`, `SCORECommandAndWarningPath`,
`VehicleSpeed`, `WarningRequest` and `CollisionWarning` singly to type its
parts and items. It declares only the scene (`PerceivedScene`) and what the
display shows (`HmiDisplayContent`). Phase 2 places the source of the vehicle
speed at the vehicle. Which element of System 1 carries vehicle speed to the
SDV Core VM stays open. Which path lets the scene leave the candidate's process
(`gapHmiSceneOutput`) also stays open.

The story holds seven scenarios. Two scenarios view the driver-assistance
increment's scenarios on the display, each tied to them by a dependency without
restating them. `SC-HMI-001` covers warning scenarios `SC-DRIVING-012` and
`SC-DRIVING-013`: the scene, the speed, and the collision warning on the
display and as a sound. `SC-HMI-002` covers no-reaction scenarios
`SC-DRIVING-014` and `SC-DRIVING-015`: the scene and the speed, with no
warning. Four scenarios add an outage in the IVI VM to those base scenarios. In
`SC-HMI-003`, the app that draws the scene ends or hangs. In `SC-HMI-004`,
Android in the IVI VM boots. In `SC-HMI-005`, Android in the IVI VM hangs with
its last frame on the display, and in `SC-HMI-006`, it restarts. One scenario
adds a missing input. In `SC-HMI-007`, the warning request stops reaching the
display during the further run of `SC-DRIVING-012` that stops the Eclipse
S-CORE path. The stop-run decision of 2026-11-18 of the driver-assistance
increment names that run, and the display shows that the warning is
unavailable. In each scenario, the driver sees the speed and the warning, or
the fact that the warning is unavailable. In each scenario, the display shows
no element as current when it is not. The display shows what the candidate
perceives, never the simulator's record of the scene. The story states the aim
of the engineering question; whether the display achieves it is the verdict of
Phase 10. Phase 5 fixes the criteria and the age from which an element counts
as late. Phase 5 also fixes how the time that the driver-assistance increment
allots from the warning request to each mode divides
(`gapHmiWarningPresentation`). No human-factors, timing, safety or compliance
claim is made.

Two corrections of Phase 2 come with Phase 4. On 2026-11-22 the owner decided
that the story gains `SC-HMI-007`: the missing-request decision of 2026-11-22.
On 2026-11-22, the owner decided that the scene carries its time, just as
vehicle speed and the warning request carry theirs. This is the scene-time
decision of 2026-11-22.

The context view frames `hmiDisplayContextConcern`. The story view frames
`hmiDisplayStoryConcern` and the Phase 1 concern `hmiDriverSupervisionConcern`,
which the story answers.

## Capability classification (Phase 3)

The increment adds no characteristic that distinguishes member products. Its
[capability classification](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_capability_classification.sysml)
records no feature candidate and no deferred scope. Core elements are common
by default and get no record.

- **The display itself:** common content of every member (ADR 0026) and no
  selectable feature for members. In the feature model, `hmiDisplay` is
  optional so configurations which are not members can leave it out (validity).
  It corresponds to that common content (admission).
- **Where it runs:** derived from the integration mode. It runs in the AAOS SDV
  guest of an integrated member, or on the Linux side of the standalone member.
  The guest is the feature candidate `hmiGuestExecutionDomain` of the Eclipse
  S-CORE middleware increment.
- **The scene:** VisionPilot's own, so it comes with the vehicle application,
  a feature of the feature model. The display of this increment belongs to the
  VisionPilot configuration, which is not a member product.
- **The speed, the warning and its sound:** no member differs by them. The
  collision warning and the indication that it is unavailable rest on
  REQ-AEBS-002, N-AEBS-008 and REQ-AEBS-013 of the product line. Neither the
  feature model nor the governed scope holds a warning mode.
- **Behavior, realization and evidence:** late content and the outages of
  Android are behavior for Phases 5 and 6. Which renderer draws what, the VMs
  of the guest, and the displays of the members are realization. The verdicts
  are System 2. None of them is a feature.
- **Scope decisions** (`gapHmiDisplayInProductLine`): four product-line scope
  questions stay open for the lifecycle decision. First, whether the scene of
  each member's driving application and the speed become common content of the
  display. Second, whether the warning and the indication that it is
  unavailable become content of every member's display. That question belongs
  to the AEBS requirements and architecture. Third, whether the acoustic
  warning becomes common content of the driver warning. Fourth, where a member
  has an AAOS SDV guest, whether the high availability renderer or an app in
  the IVI VM draws the common content. This increment admits nothing.

The one blocking check of Phase 3 evaluates the characteristics recorded.
Because this phase records none, the Method Check reports Phase 3 as having
nothing to evaluate. Review judges the classification.

## Stakeholder needs (Phase 4)

The
[stakeholder needs](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml)
say what the parties of the Phase 1 concerns expect of the HMI display. Each
need is held by the parties it serves and leads its source with the concern it
comes from. Each has one planned stakeholder review on the Phase 2 scenarios it
covers, carried out by the roles that check the answer.

- `NEED-HMI-001`: the display shows the driver the scene as the
  driver-assistance system gives it from its own perception. It marks the
  object that the system acts on. Vehicle occupants. Reviewed by `SC-HMI-008`
  on `SC-HMI-001` and `SC-HMI-002`.
- `NEED-HMI-002`: the display shows the driver the vehicle speed that the
  driver-assistance system is given. Vehicle occupants. Reviewed by
  `SC-HMI-009` on `SC-HMI-001` and `SC-HMI-002`.
- `NEED-HMI-003`: when the warning request asks for it, the display gives the
  collision warning on the display and as a sound. Without a request, it gives
  none. Vehicle occupants. Reviewed by `SC-HMI-010` on `SC-HMI-001` and
  `SC-HMI-002`.
- `NEED-HMI-004`: while the app that draws the scene or Android in the IVI VM
  is out, the speed stays on the display. In that outage, either the warning
  or, when it cannot be given, the fact that it is unavailable stays on the
  display. Vehicle occupants. Reviewed by `SC-HMI-011` on `SC-HMI-003` to
  `SC-HMI-006`.
- `NEED-HMI-005`: the display shows no element as current when it is not, and
  shows when the collision warning is unavailable. Vehicle occupants. Reviewed
  by `SC-HMI-012` on `SC-HMI-003` to `SC-HMI-007`.
- `NEED-HMI-006`: each run identifies the build and the configuration of the
  display that ran. Verification engineers and product-line engineers, who use
  the run identity in their own work. Reviewed by `SC-HMI-013` on all seven
  scenarios.

On 2026-11-22, the owner made the display-rule decision. The display shows what
the driver-assistance system perceives, right or wrong, with the object that
the system acts on marked. It does not show only what reaches the control of
the vehicle. `NEED-HMI-001` and `SC-HMI-008` carry the display-rule decision
of 2026-11-22.

Seven concerns get no need of their own. They cover the items that cross into
the display, its common content, the warning's sequence, and the outages of the
scene's drawing. They also cover which renderer draws what, the paths to the
renderers, and late and missing content. Their roles check the answer rather
than use it, as in the driver-assistance and E/E architecture increments.
Therefore, each becomes a question for a planned review. `NEED-HMI-001` names
the first two in its source, and `SC-HMI-008` asks them. `NEED-HMI-003` names
the third, and `SC-HMI-010` asks it. `NEED-HMI-004` names the next three, and
`SC-HMI-011` asks them. `NEED-HMI-005` names the last, and `SC-HMI-012` asks
it.

No need states a number or names a drawing. Phase 5 derives the requirements
and their limits. Phase 8 chooses how the app in the IVI VM draws the scene. No
need asks for gear, set speed, speed limit or another telltale. Phase 5 states
in its requirements what the scene of the pinned driver-assistance system
carries and what the warning request asks for and carries.

`SC-DRIVING-018` of the driver-assistance increment watches the collision
warning in `SC-DRIVING-012` and `SC-DRIVING-013`. `SC-HMI-010` watches those
same scenarios for another subject. `NEED-DRIVING-010` asks the candidate to
give the warning request, while `NEED-HMI-003` asks the display to give the
warning from it.

`tests/test_hmi_display_needs_requirements.py` pins the needs, their holders
and sources, the planned reviews and their scenarios, and the wording a need
may not use. The Phase 4 gates check that each need has a statement, a
stakeholder, a source, a rationale and a planned review. Review judges whether
the needs are the right ones.

## Requirements (Phase 5)

The
[requirements](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml)
state what the HMI display shall do and how each is verified. There are ten,
the cap of the scope. Each has one subject, the HMI display, derives from one
need, and has one verification method and its success criteria. They derive
from the Phase 4 needs and rest on `REQ-AEBS-002` and `REQ-AEBS-013`. Eight are
functional; Phase 6 allocates each of those to a function.

- `REQ-HMI-001` `reqShowTheSceneAsGiven`, from `NEED-HMI-001`, functional,
  test: shows each scene that reaches it, or a newer one, within the
  presentation time. It shows the scene as the driver-assistance system gives
  it, apart from the outages in the IVI VM.
- `REQ-HMI-002` `reqMarkTheObjectTheSystemActsOn`, from `NEED-HMI-001`,
  functional, test: shows the object that the system acts on, and no other. It
  shows that object apart from the objects of the scene. It gives its distance
  to the whole metre and its speed to the whole km/h.
- `REQ-HMI-003` `reqShowTheVehicleSpeed`, from `NEED-HMI-002`, functional,
  test: shows each vehicle speed, or a newer one, within the presentation time,
  to the whole km/h.
- `REQ-HMI-004` `reqCollisionWarningWhileRequested`, from `NEED-HMI-003`,
  functional, test: gives the collision warning on the display and as a sound.
  It does so while, and only while, the warning request asks for it.
- `REQ-HMI-005` `reqStartEachWarningModeWithinLimit`, from `NEED-HMI-003`, a
  performance requirement, test: starts each mode within 0.1 s of wall-clock
  time. The 0.1 s limit runs from when the start of a request reaches the
  display.
- `REQ-HMI-006` `reqShowOutdatedElementsAsOutdated`, from `NEED-HMI-005`,
  functional, test: shows each element as outdated while, and only while, it is
  outdated.
- `REQ-HMI-007` `reqShowWarningUnavailableWhileRequestOutdated`, from
  `NEED-HMI-005`, functional, test: shows that the collision warning is
  unavailable while, and only while, the warning request is outdated. It is the
  one degraded response of the set.
- `REQ-HMI-008` `reqSpeedAndWarningThroughOutages`, from `NEED-HMI-004`,
  functional, test: keeps the speed, the warning and its unavailability
  throughout each outage in the IVI VM.
- `REQ-HMI-009` `reqRendererSplitAndInputPaths`, from `NEED-HMI-004`, a design
  constraint, inspect: constrains the renderer split and input paths. The high
  availability renderer in an SDV Media VM gives the speed, the warning and its
  sound. An app in the IVI VM draws the scene, and their paths from the SDV
  Core VM stay inside the display.
- `REQ-HMI-010` `reqRecordDisplayIdentity`, from `NEED-HMI-006`, functional,
  test: records the display identity before its first frame on the display in
  each run.

A comment of terms defines each word that a statement uses. Among them are the
scene, the object that the system acts on, the warning request, and the
presentation time. They also include current and outdated, the outage in the
IVI VM, and the display identity. Each time limit names simulation time or
wall-clock time and makes no timing claim for a vehicle.

The Phase 5 decisions, each with its reason in the rationale of the requirement
that it shapes:

1. The display shows the closest object's speed in km/h as the
   driver-assistance system's fusion gives it. It keeps the sign that the
   fusion declares. A speed that the display works out itself would be an
   estimate of its own.
2. The object that the system acts on is the closest object that the fusion
   gives as valid below 150 m. At the fixed distance of 150 m, none is marked.
   The value is compared when the pin moves.
3. The display shows that object as an element of its own. It marks none of the
   objects of the scene as it, because the scene names none.
4. The display shows distances to the whole metre and speeds to the whole km/h.
   It shows the rest of the scene as the system gives it.
5. Vehicle speed is the speed that the vehicle gives the driver-assistance
   system at its input, with its sample time. It is not the copy that the
   system reads in each pass.
6. The collision warning lasts while, and only while, the warning request asks
   for it; a continuing request continues it.
7. Of the time the driver-assistance increment allots from the warning request
   to each mode, the display gets 0.1 s. That 0.1 s is wall-clock time from the
   boundary of the display. This split follows the analogy of the division on
   the path to the app of that increment. It is unmeasured for the renderer,
   for the app that draws the scene, and for the sound. Every change of what
   the display shows takes the same 0.1 s as its presentation time.
8. An element is outdated when its simulation time is over 0.2 s behind the
   newest time at the display. It is also outdated once 0.2 s of wall-clock
   time pass with no new value of its input. Each 0.2 s limit equals two
   periods of 0.1 s. Late and missing values count alike.
9. The warning is unavailable while the warning request is outdated and
   available again once it is current. A renderer that cannot give the warning
   is left for a later increment.
10. The speed and the warning hold throughout each outage in the IVI VM. While
    the app that draws the scene gives no frame, the display shows the scene as
    outdated. That happens within the limits of the term current and the
    presentation time. No probe has measured those limits for an outage. No
    limit on the return of the scene is set before a probe measures it.
11. By the owner's decision of 2026-11-17, the speed, the warning and its sound
    go to the high availability renderer. That renderer runs in an SDV Media
    VM, and the scene goes to an app in the IVI VM.
12. Before the first frame of each run, the display identity hashes five builds
    and three VM images. The hashed builds are the renderer, the app that draws
    the scene, and the vehicle data publisher. They also include the builds of
    the identity recording service and of the composition. The hashed images
    are the SDV Core, IVI and SDV Media VMs. It also hashes the sound file and
    each configuration file, and records the settings of its start. This
    follows the identity-term amendment of Phase 10.
13. No requirement carries a feature link of its own. Phase 9 links the system
    of interest to the driving application and to the AAOS SDV guest. Every
    requirement follows that link.

The rationales cite the files of VisionPilot by file name and line, and the
upstream record gives each with its path at the pinned commit.

Comments about `gapHmiWarningPresentation` and `gapHmiWarningAvailability`
record what Phase 5 fixes of those gaps and what stays open. A renderer that
cannot give the warning stays open among them. A comment about
`gapHmiRendererIntegration` records what the criteria ask of System 2. The
table of the requirements frames `hmiDisplayRequirementTraceConcern`.
`tests/test_hmi_display_requirements.py` pins the requirements, their
derivations, the terms, the comments and the table. The Phase 5 gates check
that each requirement has a statement, one subject, a derivation from a need
and one verification method. Review judges whether the requirements are the
right ones.

## Functional architecture (Phase 6)

The
[functional architecture](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_functional_architecture.sysml)
breaks the HMI display down into five functions:

- **`recordDisplayIdentity`** records the display identity before the first
  frame on the display in each run.
- **`drawScene`** draws each scene that reaches the display, with the object
  that the system acts on as an element of its own. It gives each scene that it
  draws with the time of that scene.
- **`judgeCurrency`** judges, by the term current, whether each element and
  the warning request are current or outdated.
- **`showContent`** shows the drawn scene and the vehicle speed. It shows each
  element as outdated while, and only while, it is outdated. It shows that the
  collision warning is unavailable while, and only while, the warning request
  is outdated.
- **`giveWarning`** gives the collision warning on the display and as a sound
  while, and only while, the warning request asks for it.

They are leaf actions of the functional flow
`HmiDisplayFunctionalFlow`. The flow takes the scene, the vehicle speed and the
warning request in, and gives what the display shows and the collision warning
out. Inside, the functions exchange drawn scenes and content currency. They
also record the display identity before the display gives its first frame. The
functions state what the display has to do, not what any element does at an
inspected revision; Phase 8 maps them to its software.

Four decisions shape the functional architecture:

- **The drawing of the scene stands apart.** `judgeCurrency` and `showContent`
  take nothing from `drawScene` but the drawn scenes, and `giveWarning` takes
  nothing from it at all. An outage of the drawing of the scene or of the
  environment that hosts it is an event inside the display. In that outage, the
  drawn scenes stop, and `judgeCurrency` finds the scene outdated by the term
  current. `showContent` shows the scene as outdated until the drawing gives a
  current scene again, while the vehicle speed and the warning go on. The drawn
  scenes carry the outage inside the display, so no separate function detects
  it. `judgeCurrency` finds the outage from the drawn scenes. Phase 8 maps that
  exchange to the realization.
- **The share of the display in the time.** Each mode of the warning starts
  within 0.1 s of wall-clock time after the start of a request reaches the
  display (`REQ-HMI-005`). The driver-assistance increment allots 0.2 s of
  wall-clock time from the warning request at the candidate's boundary to each
  mode. The other 0.1 s lies before the boundary of the display, on the path.
  The architecture phases of both increments place that path. Phase 8 divides
  the 0.1 s of the display among its elements.
- **States, not modes.** Phase 5 calls a form of the warning, on the display
  or as a sound, a mode. Therefore, the conditions of the display are states.
  `ElementCurrency` is outdated or current for each element on its own.
  `CollisionWarningStates` is unavailable, not asking or asking. `showContent`
  and `giveWarning` depend on the states in which their behavior differs.
- **`REQ-HMI-009` is left to Phase 8.** It constrains which elements draw the
  scene, the vehicle speed and the warning, and which paths bring their inputs.
  It does not constrain what a function does. Phase 8 carries it by the
  elements that it places, and the inspection of the realization that Phase 8
  records verifies it.

Each of the other nine requirements is allocated (`allocatedTo`) to the
functions that carry it. There are seventeen allocations in all, and each
function carries at least one. `REQ-HMI-004` and the performance requirement
`REQ-HMI-005` go to `judgeCurrency` and `giveWarning`, since the asking and
its start depend on the currency judgement. An allocation assigns
responsibility only; it claims no satisfaction.

The display in operation is the process `HmiDisplaySystemProcess`. Its
participants are the parts of the operational context of Phase 2, each acting
as the swim lane of its functions. The candidate gives the scene and the
warning request every 0.1 s of simulation time. The command and warning path
carries the warning request to the display. The vehicle gives its speed with
each world snapshot, every step of 0.05 s. The driver supervises the system
with what the display shows and gets the collision warning. The display
performs its functional flow as one action. The context of Phase 2 holds no
other presentation of the warning beside the display. Whether a build of this
display replaces the presentation of the warning in the driver-assistance
increment stays open.

The conceptual interfaces are the five ports of
`HmiDisplayFunctionalBoundary`, the display at its boundary. Three ports take
items in, each with its time: the scene, the vehicle speed, and the warning
request. Two ports give items out: what the display shows and the collision
warning. The vehicle speed and warning request items specialize the items that
the driver-assistance increment defines at its own boundary. They add nothing
to those items, so each quantity is defined once. The items carry ISQ
quantities; no vehicle signal specification is used, and the signal typing
starts at Phase 8.

Five views publish the architecture, one per SAF question:

- the breakdown `hmiDisplayFunctionBreakdownView`, which lists the items and
  the five functions of the flow but draws no item flows, and frames
  `hmiDisplayFunctionsConcern`;
- the matrix `hmiDisplayRequirementFunctionMatrixView`, with the ten
  requirements in rows, `REQ-HMI-009` an empty one, and the functions in
  columns, which frames `hmiDisplayFunctionsConcern` as well;
- the process `hmiDisplaySystemProcessView`, with its participants as swim
  lanes and the items that cross the boundary. It answers the Phase 1 concerns
  `hmiDisplayInputsConcern`, `hmiWarningSequenceConcern` and
  `hmiAndroidOutageConcern`. Because it prints no doc, the docs of the process
  and its lanes hold the warning sequence times and the outage sequence.
- the table `hmiDisplayStateTableView` of the states and what the functions
  that depend on them do in each, which answers the Phase 1 concern
  `hmiContentCurrencyConcern`;
- the tree `hmiDisplayFunctionalInterfaceView` of the five port definitions,
  each with its directed item, which frames `hmiDisplayInterfaceConcern`.

`tests/test_hmi_display_functional_architecture.py` pins the functions, their
flows and allocations, the process with its times, the states, the interfaces,
the five views and this section. The Phase 6 gates check that a function exists
and that each functional requirement is allocated to one. Review judges whether
they are the right ones.

## Logical architecture (Phase 7)

The
[logical architecture](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_logical_architecture.sysml)
answers what technology-independent logical elements realize the five
functions. The decomposition subject is the system of interest itself.
`HmiDisplayLogicalSystem` specializes the functional boundary of Phase 6, keeps
its five ports, and owns the display's inside one level below the boundary. The
context elements of Phase 2 stay outside and undivided. The package's one
usage, `hmiDisplayLogicalSystem`, exists for the views, which draw usages. It
depicts the context's `hmiDisplay`, whose definition `HmiDisplayLogicalSystem`
specializes, and is bound to nothing.

The owner decided on three logical elements for the five functions
(2026-11-24). Functions share an element when nothing requires them to be
separately placeable. They split where a requirement constrains their exchange
or demands that one keeps working when the other does not:

- **Scene drawer** carries `drawScene` alone. REQ-HMI-009 sets the drawing of
  the scene apart from the drawing of the vehicle speed and the collision
  warning. REQ-HMI-008 asks the speed and the warning to go on through each
  outage of the drawing of the scene.
- **Presenter** carries `judgeCurrency`, `showContent` and `giveWarning`. The
  three share the currency verdict, and no requirement asks one of them to go
  on when another does not. It takes nothing from the scene drawer but the
  drawn scenes, so it goes on through each outage of the drawing.
- **Identity recorder** carries `recordDisplayIdentity`. The record covers
  both other elements and comes before the first frame of either, so Phase 8
  realizes it beside their software, not inside either.

Each function is allocated to its element by a native allocation from the
definition-nested function usage Phase 6 allocated the requirements to. That
allocation is a responsibility assignment, not a realization, deployment or
runtime claim. The exchanges are connections between typed ports. The inherited
ports delegate the boundary items. The scene goes to the scene drawer and to
the presenter, and the vehicle speed and the warning request go to the
presenter. What the display shows and the collision warning leave from the
presenter. Inside, the drawn scenes go from the scene drawer to the presenter,
the one exchange between elements. The drawn scenes carry REQ-HMI-001 and
REQ-HMI-002 across two elements, and their stop leaves the vehicle speed and
the warning going, as REQ-HMI-008 asks. Nothing runs from the presenter to
another element, and the identity recorder exchanges nothing. REQ-HMI-009 keeps
the paths of the inputs inside the boundary and stays with Phase 8. Phase 8
carries REQ-HMI-009 by the elements it places on those paths, and places each
exchange on a technology. No element, port or exchange names a computer, a
process, a transport or a signal catalogue.

What crosses the boundary agrees in three places. Those places are the boundary
flows of the operational context, the ports of Phase 6, and the delegations of
Phase 7. Nothing goes back to the candidate or to the command and warning path,
and nothing comes from the driver, who only receives. No identity port: Phase 6
orders the record before the first frame by succession, with no item, so it
crosses no exchange. No liveness signal of its own: the drawn scenes carry an
outage of the drawing to the presenter, as Phase 6 decided. Phase 7 shows no
timing: Phase 8 divides the 0.1 s of the display among the elements it places.

Three concerns of this phase are held by the parties they serve. System
architects and software developers hold the structure concern, and system
architects and verification engineers hold the function mapping concern.
Systems engineers and software developers hold the internal exchanges concern.
One view answers each concern, per the method's list of views per phase. The
structure view is a tree of the SAF System Structure Definition viewpoint. The
mapping view is a matrix of function by logical element of the System Function
Mapping viewpoint. The exchanges view is an interconnection of the System
Internal Exchange viewpoint. The phase publishes three views, listed in
[`VIEWS.md`](../../textual-notation-of-model/packages/shared-assets/hmi/VIEWS.md).

`tests/test_hmi_display_logical_architecture.py` pins the system, the
elements and their ports, the exchanges, the allocations, the views and this
section.

## Physical and software realization (Phase 8)

The
[physical and software realization](../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml)
answers which software, hardware and deployment elements realize the three
logical elements. It names which elements carry each input from the SDV Core
VM to the high availability renderer and the app that draws the scene. On
2026-11-25 the owner decided the placement:

- The identity recorder is a DE4SDV service on the computer that starts the
  VMs, and that service starts them. That computer is the central computer in
  the vehicle, and the guest host on the bench. Before it starts the IVI and
  SDV Media VMs, it records the display identity. This follows the pattern of
  the identity recording application of the driver-assistance increment. The
  record is a self-report of System 1, which System 2 only reads.
- The drawn scene reaches the screen by composition, the design that Android
  SDV documents: the renderer's plane lies over the IVI plane on one display.
  With each frame it draws, the app in the IVI VM sends the renderer a
  heartbeat with that frame's scene time. While that scene is current, the
  renderer keeps the scene area transparent; while it is not, the renderer
  covers the area with its placeholder.
- In the display's runs, the IVI VM runs no other warning presentation.
  Therefore, only the renderer draws the vehicle speed or the collision
  warning. The realization, the runs and the verdicts of the driver-assistance
  increment stay as they are.
- The vehicle speed follows the vehicle's own path: an ECU measures it, and
  the vehicle network carries it to the central computer. The SDV Core VM then
  takes it in as vehicle data. A DE4SDV publisher in the SDV Core VM gives it
  to the renderer's vehicle data. On the bench the simulator stands in for the
  ECU and the network.
- No readiness session runs with this phase. One follows it, at its cost and
  with the owner's go each time.

Four software elements carry the three logical elements:

- **Identity recording service** (DE4SDV, on the central computer) carries the
  identity recorder. It has no port: it sends nothing to another element.
- **Scene drawing app** (DE4SDV, in the IVI VM) carries the scene drawer. It
  takes the scene through the SDV Gateway, draws it in the scene area of the
  IVI plane and sends the heartbeats. It draws neither the speed nor the
  warning.
- **High availability renderer** (Android SDV's, in the SDV Media VM, with
  DE4SDV changes) and the **composition of the display** carry the presenter
  together. The composition runs on the central computer. The renderer judges
  whether the scene as drawn, the speed, and the warning request are current.
  On its plane, it draws the speed, the warning, and the symbol that the
  warning is unavailable, and it gives the chime. The composition puts the
  renderer's plane over the IVI plane and adds nothing.

The presenter is allocated to both, because the drawn scene reaches the
display only through the composition. Without the presenter, the composition
would form a path from the scene drawer to the driver beside the presenter.
That would split the showing of the drawn scene, which Phase 7 rules out.
Neither element is in the IVI VM, so both go on through each outage there. The
heartbeats and the IVI plane together realize the drawn scenes of Phase 7.
There are four allocations; an allocation is a responsibility assignment,
no deployment or runtime claim.

The inputs reach the display in the SDV Core VM. The warning request comes as
the Data Tunnel topic of the driver-assistance increment, and the speed comes
as vehicle data. A context stand-in publishes the scene as a Data Tunnel topic,
because the scene's way out of the candidate stays open. The Data Tunnel
carries the scene to the SDV Gateway on the IVI VM. A DE4SDV vehicle data
publisher in the SDV Core VM gives the renderer the speed, the warning request
and the time of each scene. That publisher carries no logical element. The
physical system carries `reqRendererSplitAndInputPaths` (REQ-HMI-009) by a
dependency from its definition. The IVI VM of the display's runs is a
definition of its own, so it holds no other warning presentation. The central
computer runs the three VMs under its hypervisor. On the bench, the guest host
of INC-DRIVING-001 stands in for it, and no element of the bench is modeled
here.

Of the display's 0.1 s, Phase 8 gives 0.05 s to the hop from the SDV Core VM
to the renderer or the app. It gives the other 0.05 s to the drawing and to
the start of the sound. Both are unmeasured and revisited when a readiness
probe measures them. An outdated scene shows as the renderer's placeholder
over the scene area. In the pinned reference cluster design, that placeholder
is an opaque dark-grey bordered panel, with no placeholder tiles or dashes. An
outdated speed shows as no number, and an unavailable warning shows as one
fixed symbol; the visual design stays out of scope. COVESA VSS types the speed
at its ports. In the scene message, COVESA VSS also types the distance to the
object that the system acts on (`Vehicle.ADAS.ObstacleDetection.Distance`).
The warning request keeps the payload of the driver-assistance increment.
Every other item says in its mapping record why it is no vehicle signal. There
are eight mappings.

Four gaps of the realization state what is not settled. First is the
renderer's judging of the scene by the term current
(`gapHmiRendererJudgesSceneCurrency`). Second is the bench's feed of the speed
into the SDV Core VM (`gapHmiBenchSpeedFeed`). Third is the tolerance of a
drawn position (`gapHmiDrawingToleranceUnset`). That tolerance is set with the
app's drawing and stays open until then, into the baseline if need be. Fourth
is the renderer's hardcoded Imperial speed unit
(`gapHmiRendererSpeedUnitImperial`, GAP-HMI-006). That gap keeps the pinned
reference app on mph with no configuration, RPC or locale switch to km/h. A
fourth earlier gap, GAP-HMI-004, on the display identity, is retired. The
identity-term amendment of Phase 10 makes the term name the builds of the
vehicle data publisher, the identity recording service, and the composition.
That amendment also adds the image of the SDV Core VM. The scene-form
amendment of Phase 10 types `DisplaySceneMessage` in a form of the display's
own. `HmiDisplaySoftwareRealization` specializes the framing's
`HmiDisplaySystem`, so the realization is the subject of the requirements
that the cases verify.
Comments on the framing's gaps record bounded host-processor readiness probe
D6 (2026-11-28) with unmodified HAR on cloud host processors (W1 to W4 and
W6). They also state what remains unobserved on the bench: SDV Core transport
(`vehicle-speed-ext`), two-plane composition, and sound capture. They also
leave unobserved the IVI image running the app with scene-time heartbeats and
GPU-less bench hardware. The changes to the projects of the renderer and of
the candidate stay gaps, and nothing is written to their maintainers.

Three alternatives were not selected: the recorder inside the SDV Core VM, and
the app streaming its drawn frames to the renderer. Putting the speed on the
Eclipse S-CORE path was also not selected.

Three views answer the concerns of this phase. The structure view is a tree of
the SAF Physical Structure Definition viewpoint. The mapping view is a matrix
of logical element by software element of the Physical Logical Mapping
viewpoint, which also frames `hmiRendererAllocationConcern`. The paths view is
an interconnection of the Physical Internal Exchange viewpoint, which frames
`hmiRendererPathConcern`. They are listed in
[`VIEWS.md`](../../textual-notation-of-model/packages/shared-assets/hmi/VIEWS.md).

`tests/test_hmi_display_physical_software_realization.py` pins the elements,
their ports and paths, the allocations, the mappings, the views and this
section.

## Variability and configuration (Phase 9)

[`hmi_display_variability_configuration.sysml`](../../textual-notation-of-model/packages/features/hmi/hmi_display_variability_configuration.sysml)
answers which configured product the HMI display belongs to, and with which
selections. Phase 3 recorded no feature-model delta and placed the display in
the VisionPilot configuration. Therefore, Phase 9 adds no feature, constraint,
shared asset, configuration, receipt or projection.

- **The configuration.** The framing names the display of the
  driver-assistance increment's VisionPilot configuration (owner decision of
  2026-11-17), so the configured product reuses
  `driverAssistanceVisionPilotSCOREReference`. That configuration selects
  VisionPilot, Eclipse S-CORE, Linux and KVM on the main side, and Android
  with the AAOS SDV middleware in the guest. It also selects the camera and
  the HMI display. It selects adaptive cruise control and lane-keep assist,
  which this increment does not judge (Phase 3). They come with the
  configuration, and this increment claims nothing of them. The receipt
  records the configuration as **valid, and the governed scope does not admit
  it**, for the reasons that the driver-assistance increment states. The same
  configuration configures DRIVING-CONFIG-002: a configuration can configure
  more than one configured product. The display reuses the existing selection
  and projection. Changes to shared SysML assets can trigger the privileged
  PLE authority workflow even when the selection stays the same.
- **The configured product.** `HMI-CONFIG-001` types its platform stack by the
  projection `DriverAssistanceVisionPilotSCOREReference` and composes the Phase
  8 realization `HmiDisplaySoftwareRealization`. Two bindings bind the central
  computer's platform and hypervisor, referenced by Phase 8, to the selected
  Linux and KVM. KVM runs in the kernel of the main-side operating system. The
  operating system of the SDV Media VM stays unbound. No source that DE4SDV
  keeps names it, and the stack has no layer for a VM of the guest. The guest
  layers of the realization stay owned beside the guest operating system and
  the guest middleware of the stack. Those layers are Android in the SDV Core
  VM and the IVI VM, plus the AAOS SDV middleware in the SDV Core VM. So the
  stack is not their only owner, and a test keeps them typed by the
  definitions of the selected variants. The identity binds the SHA-256 of the
  receipt, and Phase 10 evidence binds the identity. Dependencies record the
  trace to the Phase 8 usage and the three open gaps of Phase 8 that the
  product inherits, GAP-HMI-001, GAP-HMI-003 and GAP-HMI-006. GAP-HMI-002 is
  not among them. On the bench, the simulator stands in for the ECU that
  measures the vehicle speed, and the gap is the feed of that stand-in. The
  definition specializes no member-product type.
- **The links of rule 5.** Until the configuration evaluator reads links of
  increment elements and the existing links have moved, rule 5 takes its
  dependency form (ADR 0027 decision 8). The links are declared with their
  clients, in the framing. No check reads them:
  `tests/test_hmi_display_variability_configuration.py` pins each link, and
  that no feature-model or configuration document names an element of the
  increment.
- **The system of interest.** `hmiDisplaySystemOnVisionPilotFeature` and
  `hmiDisplaySystemOnGuestAndroidSDVFeature` make it depend on `visionPilot`
  and `guestAndroidSDV`. By ADR 0026, every member product is to have an HMI
  display, and what it shows in each is open. This system of interest is the
  VisionPilot configuration's display inside the AAOS SDV guest. Therefore, it
  enters a member product only with both features. The binding form gives an
  element one link and derives no variant for this pair. Therefore, the move of
  the links takes this combination to the owner. By the owner decision of
  2026-11-26 the requirements follow the system of interest. A comment about
  `gapHmiDisplayInProductLine` records the owner direction of the same day.
  Every member's display is to show the vehicle speed, the collision warning,
  the outdated marks, and the scene. It is also to stay independent of the
  driving application that feeds it. It is a direction for the open scope
  decisions and changes no member.
- **The requirements.** Every requirement follows the system of interest, and
  none carries a link of its own. `REQ-HMI-004`, `REQ-HMI-005` and
  `REQ-HMI-007` name the warning request, which the driver-assistance increment
  gives only with both features.

Two tree views answer the phase's questions. One shows the selections of the
projection (Product Line Configuration viewpoint). The other shows the assembly
of the product with its two parts, its two bindings, and the
configured-product usage (Product Model Assembly viewpoint). Their diagrams
come from the licensed Syside run;
[`VIEWS.md`](../../textual-notation-of-model/packages/features/hmi/VIEWS.md)
lists the views.

## Verification and evidence (Phase 10)

[`hmi_verification.sysml`](../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml)
states how each requirement will be judged before any run, so that each verdict
is read against a case written first. This first slice is model only: no case
has started, no evidence record exists, and every requirement keeps
`NotStarted`. The five choices of the slice follow the owner decision of
2026-11-26, as INC-DRIVING-002 took them. First, one case per requirement, an
outcome vocabulary of the increment's own, and the claims now. Second, one
evidence record per run and the test environment as a gap.

- **One case per requirement.** VC-HMI-001 to VC-HMI-010 verify REQ-HMI-001 to
  REQ-HMI-010. Each binds the subject of its requirement to the realization of
  the HMI display in HMI-CONFIG-001 on the bench. Each checks the success
  criteria of its requirement and adds none. The bench refers to the configured
  product, owns nothing and is no product selection.

| Case | Requirement | What it reads | Method |
|---|---|---|---|
| VC-HMI-001 | REQ-HMI-001, the scene as given | the runs of SC-HMI-001 to SC-HMI-007 | test |
| VC-HMI-002 | REQ-HMI-002, the object that the system acts on | the runs of SC-HMI-001 to SC-HMI-007 | test |
| VC-HMI-003 | REQ-HMI-003, the vehicle speed | the runs of SC-HMI-001, SC-HMI-002 and SC-HMI-007 | test |
| VC-HMI-004 | REQ-HMI-004, the collision warning while requested | the runs of SC-HMI-001, SC-HMI-002 and SC-HMI-007 | test |
| VC-HMI-005 | REQ-HMI-005, each warning mode within its limit | the runs of SC-HMI-001 and SC-HMI-002 | test |
| VC-HMI-006 | REQ-HMI-006, outdated elements | the runs of SC-HMI-001 to SC-HMI-007 | test |
| VC-HMI-007 | REQ-HMI-007, the warning unavailable | the runs of SC-HMI-001 to SC-HMI-007 | test |
| VC-HMI-008 | REQ-HMI-008, the speed and the warning through outages | the runs of SC-HMI-003 to SC-HMI-006 | test |
| VC-HMI-009 | REQ-HMI-009, the split of the renderers and the input paths | no run: the Phase 8 realization | inspection |
| VC-HMI-010 | REQ-HMI-010, the display identity | the runs of SC-HMI-001 to SC-HMI-007, and outside them a display with one changed part | test |

- **Outcome and verdict.** The increment's own `HmiDisplayEvidenceOutcome` has
  the six literals of the driver-assistance increment.
  `MapHmiDisplayEvidenceOutcomeToVerdict` maps the two pass outcomes to pass,
  `failObservedBehavior` to fail, `errorEvidence` to error and the rest to
  inconclusive. A run that is missing, or whose record is partial, is
  inconclusive, never pass. While the tolerance of a drawn position is not set
  (GAP-HMI-003), VC-HMI-001 gives `inconclusiveMissingEvidence` for evidence
  that meets every other clause of its criterion.
- **One evidence record per run.** Every case that reads a run reads its
  `RetainedHmiDisplayRunEvidence`. That record holds HMI-CONFIG-001, the
  receipt digest, the model revision, the run, and its scenario. It holds the
  display identity record of REQ-HMI-010 and the engineer who hashes the named
  files again. It also holds the candidate identity record of the
  driver-assistance increment and the simulation-clock and wall-clock spans,
  kept apart. Finally, it holds the observations that Phase 5 asks of System 2
  and the claim boundary of the record. The inspection of REQ-HMI-009 keeps
  its own record, `RetainedHmiDisplayRealizationInspection`.
- **Claims before evidence.** Eight claims, one for each Phase 1 concern whose
  question the ten cases answer: `hmiDisplayInputsConcern`,
  `hmiContentVarianceConcern`, `hmiWarningSequenceConcern`,
  `hmiContentCurrencyConcern`, `hmiAndroidOutageConcern`,
  `hmiRendererAllocationConcern`, `hmiRendererPathConcern` and
  `hmiDisplayVerdictConcern`. Each has an argument that cites the cases whose
  requirements name its concern; the argument for `hmiDisplayVerdictConcern`
  cites all ten. Ten counter-claims restate the non-claims of the framing and
  of the open gaps, each tied to its record. First: a recording of a display
  that looks right is no verdict, and the simulated configuration only. Next:
  no evidence from the results of the driver-assistance bench, the scene from
  a stand-in, and no judgment of the candidate's perception. Last: no
  compliance or approval, no member product, no upstream endorsement, the
  drawing tolerance not set, and the open test environment. The claims, the
  arguments and the counter-claims specialize the kernel's assurance kinds;
  nothing is satisfied.
- **The test environment** stays open as GAP-HMI-005, continuing the readiness
  questions of Phase 8. Readiness probe D6 (2026-11-28) ran unmodified HAR at
  `951af0fd` with the three VMs on cloud host processors (W1 to W4 and W6).
  That probe is not verification evidence. It leaves open GPU-less bench
  hardware, transport from a producer in the SDV Core VM (`vehicle-speed-ext`),
  and the composition of the two planes. It also leaves open the IVI image with
  scene-time heartbeats, the capture of the sound, and the feed of the
  simulator's speed (GAP-HMI-002). It further leaves open what stands in for
  the source of the scene, and HAR changes for collision warning, scene
  currency and km/h (GAP-HMI-006). Further bench probes run only on the owner's
  word.
- **No validation case.** The validation of the needs stays planned in Phase 4
  (SC-HMI-008 to SC-HMI-013).

Three amendments of earlier phases come with this slice. The identity-term
amendment of Phase 10 makes the display identity name the elements that Phase 8
places inside the display, and so retires GAP-HMI-004. The scene-form amendment
of Phase 10 types `DisplaySceneMessage` in a form of the display's own, under
the owner direction of 2026-11-26. Under that direction, each driving
application gives its scene in that form through a translation of its own.
`HmiDisplaySoftwareRealization` specializes the framing's `HmiDisplaySystem`,
so the realization in HMI-CONFIG-001 can be the subject that the cases bind.
Phase 8 also takes two corrections in place. COVESA VSS types the distance to
the object that the system acts on in the scene message, and GAP-HMI-003 is
carried open.

One view answers the phase's question, a tree of the Argumentation Assurance
viewpoint. It shows the claims with their arguments and the cases they cite,
the evidence records, and the bench. It also shows the counter-claims, the
records they are tied to, and the gaps. It frames `hmiDisplayVerdictConcern`.
Its diagram comes from the licensed Syside run;
[`VIEWS.md`](../../textual-notation-of-model/packages/shared-assets/verification/VIEWS.md#hmidisplayassuranceview)
lists the view.

## What the framing already records as open

Each point is a gap of the model, in the model's own words.

- **No scene output** (`gapHmiSceneOutput`). At the inspected revision, the
  candidate builds a top-down scene of its lane, its path and its detections
  only inside its own visualization. It does so only when that visualization is
  built with it, which upstream's build does not do by default. The
  configuration that the driver-assistance increment realizes for the candidate
  keeps the visualization in the candidate's loop off. That increment's
  visualization recorder is an observer of System 2 in the candidate's process.
  It draws upstream's visualization into the bench's recording only, from a
  copy that a second hand-off in the loop gives it.
- **What the scene can carry** (`gapHmiSceneContent`). The candidate's
  detections carry a level for their place relative to its path, such as in its
  lane or in the next. That level is not a type of object.
- **No collision warning in the renderer** (`gapHmiRendererCollisionWarning`).
  The vehicle data of the high availability renderer holds the vehicle speed
  but no collision warning.
- **The renderer on the bench** (`gapHmiRendererIntegration`). No high
  availability renderer has run on the DE4SDV bench.
- **Two presentations of the warning** (`gapHmiWarningPresentation`). The
  driver-assistance increment realizes the collision warning with an app in the
  IVI VM, a build item of its bench. It allots 0.2 s from the warning request
  to each mode. Of that 0.2 s, 0.1 s goes to the path to that app and 0.1 s
  goes to the app. Its realization records the high availability renderer for
  that warning as an alternative that the owner did not select for it on
  2026-11-17 (ALT-DRIVING-HARWARNING-001). Whether a build of this display
  replaces that app in the VisionPilot configuration is open. How the 0.2 s
  divides on a path to the SDV Media VM is also open.
- **No indication that the warning is unavailable**
  (`gapHmiWarningAvailability`). At the inspected revision, the candidate gives
  no indication that its warning is unavailable. The driver-assistance
  increment leaves the failure and unavailability signals of the warning out of
  its scope.
- **The guest layout of the members** (`gapHmiMemberGuestLayout`). ADR 0025
  gives the S-CORE-integrated member of ADR 0023 a guest partition of two VMs.
  Those VMs are an SDV Core VM and an IVI VM that runs the HMI application. The
  Eclipse S-CORE middleware increment assumes that this HMI application is an
  informational display, not the AEBS driver warning (ASM-MW-024). A renderer
  in an SDV Media VM adds a third VM to the guest.
- **No Linux-side display** (`gapHmiStandaloneLinuxDisplay`). The standalone
  member selects the HMI display, common content of every member product (ADR
  0026). It has no AAOS SDV guest, so its display is a Linux-side display, and
  no such display exists. No shared asset implements one, and the standalone
  member selects a display that has no realization.
- **A headless guest with a display** (`gapHmiAAOSIntegratedGuestDisplay`).
  The AAOS-integrated member, MW-CONFIG-001, selects the HMI display, which it
  holds in its AAOS SDV guest (ADR 0026). Its configured member models a
  headless guest: its guest middleware is a headless SDV Core boundary, and
  its retained evidence names the headless sdv_core_cf image. Its guest now
  needs a display.
- **The HMI display's place in the product line**
  (`gapHmiDisplayInProductLine`). The governed scope holds the HMI display as
  common content of every planned member, bound during Development. Every
  member configuration selects the feature hmiDisplay, which corresponds to
  that common content. Where the display runs follows the integration mode. It
  runs in the AAOS SDV guest of the two integrated members, and on the Linux
  side of the standalone member. No shared asset implements the display yet,
  and what it shows in each member is open. The owner decided on 2026-11-21
  that this increment records the two gaps that the scope revision leaves in
  the members (gapHmiStandaloneLinuxDisplay,
  gapHmiAAOSIntegratedGuestDisplay).
- **No upstream contact** (`gapHmiUpstreamContact`). The maintainers of the
  display safety of AAOS SDV and of the candidate application are not yet
  involved.

The gaps of the scene rest on the
[VisionPilot section](../../textual-notation-of-model/packages/features/hmi/upstream.md#visionpilot-scene)
of the upstream record, and those of the renderer on its
[renderer section](../../textual-notation-of-model/packages/features/hmi/upstream.md#high-availability-renderer).

## Boundaries

The HMI display of the VisionPilot configuration is a proposed **System 1**
subject. It includes what the display shows and where, plus the app in the IVI
VM that draws the scene. It includes the high availability renderer in an SDV
Media VM, which draws the speed and the warning and gives the warning's sound.
It also includes the paths from the SDV Core VM to both. Two parts of
**System 1** sit outside its boundary, and neither is an enabler. One is the
candidate application, which perceives, plans and requests the warning. The
other is the Eclipse S-CORE path that carries its outputs to the SDV Core VM.
Which part of System 1 brings the vehicle speed to the SDV Core VM is for the
architecture phases to place. The following items are **System 2** enablers,
not vehicle features. They are CARLA, the cloud hosts, the scenario runner, and
the means that make Android in the IVI VM hang, end and restart. They also
include the record of what the candidate gives, the capture of the display and
of the sound, the evaluators, and the recordings. The capture observes the AAOS
SDV and is no part of it.

The renderer's drawing of the speed and the warning is examined as behavior on
the bench. It is no safety claim: the documentation calls the renderer a
quality management process. The reference safety monitor of AAOS SDV carries no
ASIL certification, and this increment certifies nothing.

## Next obligation and execution limits

Use the Method Check of the reviewed pull request to select the next
obligation, not the phase number alone. Phase 3, the capability classification,
records no feature-model delta, and review judges it. Its one blocking check
has nothing to evaluate, so the Method Check lists Phase 3 as vacuous, with a
prompt for review. The next model obligation is **Phase 10**: verification and
evidence, its second slice. That second slice follows the readiness probes and
adds the bench, the runs, the retained records, and the statuses. The first
slice holds the cases that `verificationCaseVerifiesRequirement` and
`requirementVerifiedByVerificationCase` read;
`verificationCaseHasEvidenceRecordOrStatus` stays advisory until runs exist.
With those two checks met, the first open blocking check of the Method Check is
Phase 11's `incrementHasBaselineDecision`. Do not jump from the cases to
implementation before the probes, and claim no runtime gate. On 2026-11-21 the
owner decided that the increment goes on without waiting for Phase 10 of the
driver-assistance increment. Phase 3 and later phases waited for the revision
of the governed scope, which the model now holds, so they go on. On 2026-11-17
the owner decided that the readiness probe of the high availability renderer
runs with its cost put to him first.

Involve the upstream maintainers before deep adoption, and show them a result
about their project before it is published. Before a paid cloud run, refresh
the regional price, the capacity and the available credit, and obtain the
owner's authorization for the campaign. Before that run, also verify a bounded
shutdown with the evidence exported first. Starting this increment launches no
compute and authorizes no spend.

## Check the framing change

Run `sysand sync`, `python scripts/check_repo.py`,
`python scripts/smoke_test.py` and
`python -m pytest tests/test_hmi_display_framing.py
tests/test_hmi_display_functional_architecture.py
tests/test_hmi_display_logical_architecture.py
tests/test_hmi_display_physical_software_realization.py
tests/test_hmi_display_variability_configuration.py
tests/test_hmi_display_verification_evidence.py -q`. These are
repository and lexical checks, not SysML semantic validation and not runtime
verification. Use `python scripts/validate_sysml.py` where a licensed validator
is available, or request the maintainer-run **Privileged Syside Validation** on
the reviewed head. The framing view and its published diagram come from that
Syside run.

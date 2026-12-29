# AEBS operational story: approaching a car in the same lane

The subject vehicle follows a passenger car. As the gap closes, a rear-end
collision becomes imminent. This example assumes that the Advanced Emergency
Braking System (AEBS) is available under the selected operating conditions.

In the model, AEBS detects the risk and warns the driver when the selected
profile requires a warning. The driver can consciously override the intervention.
AEBS commands emergency braking if the activation conditions hold and no
override prevents intervention.

## Read the vehicle model

Follow `vehicleTargetForwardCollisionStory` in the
[operational context](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_operational_context.sysml).
The story excludes pedestrian and bicycle targets and traffic that cuts in or
out of the lane. It sets no values for speed, distance, road adhesion, weather
or target conditions.
The [product-line scope](../../../model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml)
identifies vehicle-target AEBS as a common capability.

Start with `N-AEBS-001` in the
[product needs and requirements](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml).
Check the open criteria for intervention, non-activation, override and failure
handling. The [assurance model](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml)
assigns trace maintenance to the engineering team, not the vehicle.

## Start before the vehicle decides

Read `approachVehicleTarget` in the [vehicle-target encounters](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_vehicle_target_encounters.sysml).
It uses the same vehicle, driver, target and road. The original story covers
the same-lane response. The new story also covers approaches that need
neither a collision warning nor emergency braking. Ordinary braking may
still be necessary. These are draft expectations.

Ask the driver, occupants and other road users about both missed and
unnecessary intervention. Follow each `Contrast` dependency to its two
examples. For `lostTargetReport`, stop when the application stops reporting
the car. What can the vehicle still observe? Would that information separate
a completed turn from a car stopped across the path in time to act?
If the observations fit both, record the uncertainty. Do not infer clearance,
order a stop or authorize a restart from the missing report alone.

Use the [driving situations](../../../textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_operational_context.sysml)
as references for the following comparisons, not as evidence for AEBS:

| Reference | Initial speeds in km/h | What changes the expected response? |
| --- | --- | --- |
| `SC-DRIVING-012` | 20, 42 or 60 towards a stopped car | Check a missing report, a missing cycle and too little braking in the lane. Move the car to the roadside with the same missing report. |
| `SC-DRIVING-013` | 30 or 60 behind a car at 20 | Compare early slowing, a driver response to a warning and too little braking. |
| `SC-DRIVING-014` | 30 towards a tight bend | Follow the curved path past the car just outside the guard pipes. |
| `SC-DRIVING-015` | 40 behind a car turning at a corner | Compare a clear path with a turn that leaves the car in the way. |

Report the bend and turn separately. These guidance situations lie outside
the driving candidate's declared conditions. The speeds are comparison
settings, not activation limits. Only the evaluator may use scenario labels
and simulator ground truth. Distinguish a request from a warning the driver
receives and from the braking the vehicle applies. Review timing, braking
demand and relative impact speed against the applicable criteria before
judging performance.

## What the bench can show

The [simulation deployment](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_simulation_deployment.sysml)
separates the candidate software from the simulator and evidence collector.
The [simulation controls](aebs-simulation-deployment/README.md) give the pinned
sources and setup conditions. Diagnostic timeout and hysteresis remain
provisional pending timing, scheduling and fault-injection review.

[INC-AEBS-009A](../../../implementation/aebs-autoware-executable-bench/README.md)
covers the build, map-enabled launch and typed endpoint readiness only.
The run captured the diagnostic but no independent proof that the graph
parsed correctly or produced the intended output.

[INC-AEBS-009B](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_evidence.sysml)
covers the nominal warning request and direct braking request for a moving target.
[INC-AEBS-009C](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_partial_intervention_verification.sysml)
provides partial evidence for a stationary target. It follows the intervention
diagnostic through the minimum risk manoeuvre and command gate.
Neither case establishes physical braking performance, product requirement
satisfaction or UNECE R152 compliance.

For the original charter, validation questions and deployment review records,
see the [pre-consolidation snapshot](../../../configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md)
and its tag `baseline/pre-mbple-consolidation-2026-12`.

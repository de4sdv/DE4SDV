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

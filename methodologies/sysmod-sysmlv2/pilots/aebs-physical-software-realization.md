# Vehicle-target AEBS: Autoware source review

**Draft, INC-AEBS-007.** Is the pinned Autoware AEB package suitable for a
simulation-first pilot? The [source contract](aebs-physical-software-realization.yaml)
records the inspection, upstream files, default remaps and blocking defects.
The [physical software model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_physical_software_realization.sysml)
owns allocations, typed ports, delegation and mapping dispositions. Read
“available” as source availability at this pin and configuration, not acceptance.

## Release conditions

- `BLK-AEBS-PHY-001`: The upstream default enables the predicted-trajectory
  branch. `DEF-AEBS-PHY-001` blocks it until an upstream fix or reviewed
  patch and executed tests establish a usable branch.
- `BLK-AEBS-PHY-002`: `DEF-AEBS-PHY-002` blocks acceptance of the pinned
  launch XML. Correct or remove the undeclared odometry remap, review the
  intended interface and execute launch validation. Direct node launch
  bypasses the stale remap. It does not repair the upstream file.
- `BLK-AEBS-PHY-003`: Require downstream allocation and executed end-to-end
  evidence in INC-AEBS-008/009 before claiming emergency intervention or
  braking. The ERROR-level `aeb_emergency_stop` diagnostic is a source
  contribution, not a realization allocation for emergency coordination.
  It is neither `EmergencyInterventionRequest` nor evidence of AEBS failure.
- `BLK-AEBS-PHY-004`: Allocate, implement and verify every outstanding
  [logical responsibility](aebs-logical-architecture.md) before claiming
  complete realization. The source findings below identify what is missing.

Every downstream element, interface, retention/release rule, failure mode,
and test result must be selected and verified before making an
emergency-intervention or braking-actuation claim. The diagnostic must not
be wired directly to an actuator or described as a brake command.

At inspection, `autoware_diagnostic_graph_aggregator` could bridge `/diagnostics`
to `/system/operation_mode/availability`. The inspected scenario-simulator
adapter entry was commented out. The review found no verified active upstream
route for this task. `autoware_mrm_handler` consumes availability, not the AEB
diagnostic directly. Verify the configured route, emergency/MRM handler,
command gate, vehicle interface and brake ECU/actuator independently.
A simulator does not establish real brake actuation.

## Limits of this inspection

Typed polling, transforms and local processing do not establish normalization,
freshness, consistency, validity, timing or an independent observation-health
output. The IMU path exists, but its horizon, frame, timing, validity and
uncertainty lack acceptance evidence. Point-cloud clustering and path filtering
and the predicted-object branch depend on configuration. Neither establishes
target relevance. RSS-distance checks and collision persistence do not establish
thresholds, operating range, timing or braking assumptions.

The local collision decision and Autoware-state check lack driver override,
full eligibility and inhibition policy, and arbitration against degradation
and other commands. Emergency-state retention and release authority remain
open. The node supplies no warning request, escalation, timing, modality or HMI
integration. Input-presence checks and diagnostic reporting do not implement
availability states or stale, inconsistent and failed-input policy. Transient
metrics, diagnostics and debug outputs lack an evidence-event schema,
persistence, provenance, time alignment, retention and acceptance criteria.

## Separate the proposal from execution

INC-AEBS-007 proposed the IMU path without predicted trajectories. It did not
execute that proposal. Inspect the later [simulation controls](aebs-simulation-deployment/README.md),
[bench lock](../../../implementation/aebs-autoware-executable-bench/runtime-lock.yaml)
and [launch composition](../../../implementation/aebs-autoware-executable-bench/src/de4sdv_aebs_bench/launch/aebs_bench.launch.py)
for the selected configuration and remaps. Bounded bench results apply only
to the runs that recorded them.

For a pilot, pin every parameter and remap. Build and launch the exact source
with a corrected or replacement launch contract. Exercise input health,
collision and non-collision cases. Check diagnostic levels, timing, persistence
and release. Verify downstream emergency handling separately.

The inspection establishes no runtime behavior, calibrated requirement
satisfaction, safety, real-vehicle execution, brake actuation or production
readiness. It makes no UNECE R152 compliance, certification or homologation
claim. The reviewers reported no upstream contact or fix.

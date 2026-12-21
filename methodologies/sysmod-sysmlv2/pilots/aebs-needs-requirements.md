# Review an AEBS requirement

Start with the [vehicle story](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_operational_context.sysml).
The story covers a vehicle target. Pedestrian and bicycle targets remain separate proposals.
The [scope model](../../../model-based-product-line-engineering/scoping/de4sdv_aebs_product_line_scope.sysml) determines what is common to the planned members.
A [regulatory source](aebs-regulatory-source.yaml) identifies a document, not its applicability or proof of compliance.

## Follow one decision

1. Open `aebsStakeholderNeedsView` in the [shared vehicle requirements](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml).
   Use the table to find the need. Open its declaration to check the subject and follow links in the source.
2. Follow `DerivesFromNeed` from `needTrustworthyInterventionDecisions` to `reqResistFalseReaction`.
   Silence in the absence of risk protects trust. It does not show that the vehicle can mitigate a collision.
3. Find the requirement in `aebsRequirementsView`. Read its English constraint and follow the dependencies in the model.
   For example, `nonActivationScenarioGap` explains why a quiet bench run alone cannot settle this requirement.
4. From the need, follow `ValidationPlanningAssociation` to the review question and the record the reviewer plans to produce.
   This checks stakeholder intent. It is not a test of a vehicle.

For assurance work, use `aebsAssuranceStakeholderNeedsView` and `aebsAssuranceRequirementsView` in the
[engineering model](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml).
The team maintains the links through `traceStewardship`. The vehicle's `recordEvidence` action cannot do that work.
The [planned inspections](../../../textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_inspections.sysml) concern one revision of that work.

## Separate the plan from the result

Each requirement owns a separate `verificationPlan` document, for example `reqResistFalseReaction::verificationPlan`.
Read it with `verificationMethod`, `verificationStatus` and the gap dependencies on the requirement.
For an inspection, compare the team's register with those model records at the same revision.
A missing plan is a defect. An explicit empty criterion gap refers to the inspection criteria, not to the vehicle.
`VVStatus::NotStarted` does not mean that no related bench work exists.
The [scenario cases](../../../textual-notation-of-model/packages/shared-assets/verification/scenario-manifest.json) check narrower evidence contracts.
If a contract has a relevance dependency, follow it to the candidate. Do not count it as a direct verification case.
For example, the warning contract cannot establish that the vehicle detects risk. Failure detection also needs its own evidence.

- The [moving-target record](../../../implementation/aebs-autoware-nominal-vehicle-target-bench/evidence/009b/scenario-evidence.json) covers a coordinator warning and braking path, not what the driver perceived.
  For `evidenceContractFreshOverrideClear`, the observer saw coordinator reports. Record the stamped input independently in a new run to address `overrideObservationGap`.
- The [stationary-target record](../../../implementation/aebs-autoware-stationary-target-bench/evidence/009c/scenario-evidence.json) covers part of the emergency path, not nominal braking.
- The [override campaign](../../../implementation/aebs-autoware-nominal-vehicle-target-bench/evidence/009d/campaign-manifest.json) used six profiles. Its response mapping does not select a product response.

Use the [bench register](../../../implementation/aebs-autoware-executable-bench/increments.yaml) to distinguish implemented contracts from executed campaigns.
Settle the criteria for each member before planning a direct product case. Never transfer criteria between target classes.
A link alone records neither a run nor a verdict.

## Review history

The [snapshot](../../../configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md) identifies the original model revision.
See the [problem statement and its source](../upstream.md#aebs-problem-statement) for the pilot's scope.
The [original quality findings](https://github.com/de4sdv/DE4SDV/blob/b0ac2668f02af74117e9341fc2021931fbb972c9/methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.yaml#L204-L232) explain earlier corrections, including the change of parent for false reactions.
Check that one named subject performs one action under explicit conditions. Use defined terms and consistent units.
Ask how the reviewer would measure the response, its range and its timing.
Close each relevant finding or record who accepted the exception and why.

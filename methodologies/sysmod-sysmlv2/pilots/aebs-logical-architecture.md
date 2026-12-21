# Review the logical design of vehicle-target AEBS

**Draft review, INC-AEBS-006.** Can a physical realization rely on these
contracts? Check the [logical model](../../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_logical_architecture.sysml)
for structure, exchanges, state ownership and allocations. Its SAF conceptual
views show where one action needs several owners. A named exchange is not a
complete schema, even when the item already has attributes.

## Review a design choice

Start with `VehicleTargetAEBSLogicalSystem`. Its documentation explains the
first realization, the alternatives and the boundary with platform services.
Follow `EmergencyInterventionRequest` back to its functional source. Check
who decides to intervene, who retains the request and who can release it.
Do not infer actuator behavior from a request.

## Check the contract before selecting a provider

Read the open questions on the responsible part definitions. For example,
compare the motion fields with the assumptions that `EgoPathPrediction`
needs. Then check whether `TargetProcessing` can place a target on that path.

The gaps do not block conceptual decomposition. Resolve the missing semantics
before using the affected interfaces as a physical baseline. Compare the
[source review](aebs-physical-software-realization.md) with the open questions.
A source inspection cannot establish complete realization or compliance.

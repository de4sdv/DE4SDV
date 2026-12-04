# Result Algebra — normative schema spelling (Package A)

This document fixes the exact field spellings, allowed values, and the complete
finite reason vocabulary for the deterministic method-conformance engine. It
implements the frozen baseline §8 ("Final schema spelling and the complete
finite reason vocabulary are fixed in Increment A") without changing any rule.
Source of authority: [conformance-baseline.md](conformance-baseline.md)
(digest `427410f3070ed591287ec0dd3b819be7e95ee22fa7608b4c87d1e82192abd661`).

## Fields and permitted values (exact spelling)

```text
assessment_coverage   : "ASSESSED" | "UNASSESSED"
evaluation_state      : "COMPLETE" | "INDETERMINATE" | "ERROR" | null
conformance_verdict   : "PASS" | "FAIL" | "NOT_APPLICABLE" | null
readiness             : "READY" | "BLOCKED"          (only inside a readiness block)
readiness_target      : { type: "TASK_ENTRY" | "PHASE_EXIT" | "PR_MERGE", id: string }
reason_codes          : [ ReasonCode, ... ]           (machine-readable, finite vocabulary below)
```

`null` is JSON null — not a string, not a hidden default, not PASS, and not
`NOT_APPLICABLE`. Values are exact-match strings; comparisons are case-sensitive.

## Finite reason vocabulary (complete, v1)

```text
CONTRACT_UNAVAILABLE      no executable contract exists for the unit
OUTSIDE_REQUESTED_SCOPE   unit exists but is not selected by the declared scope
NOT_ATTEMPTED             no evaluation was attempted for the unit
APPLICABILITY_UNRESOLVED  applicability could not be established either way
INPUT_UNAVAILABLE         a necessary input, reference, or page is missing or truncated
INVALID_CONTRACT          contract failed validation (duplicate ID, unknown predicate,
                          type mismatch, invalid bounds, unknown status literal,
                          unresolved policy reference, unsupported applicability form,
                          invalid dependency structure)
BINDING_MISMATCH          identity/integrity mismatch between bound artifacts
SCOPE_RESOLUTION_ERROR    invalid or ambiguous selector; failure to resolve scope
POPULATION_POLICY_VIOLATION  non-empty population required but empty under the
                          declared policy (diagnostic, verdict is FAIL)
EVIDENCE_SCOPE_MISMATCH   declared execution scope does not match the tested scope
ACCEPTANCE_AUTHORITY_MISSING  no attributable authorized acceptance decision exists
STALE_INPUT               delivery input moved or was re-read as changed (delivery projection)
REQUIRED_RELATION_MISSING  required relation demonstrably absent in a complete, correctly
                          resolved scope (completeness flag must be COMPLETE)
EXECUTION_FAILED          an execution record exists for the subject but its observed
                          result does not satisfy the obligation's required outcome
EVALUATOR_FAILURE         the evaluator could not complete a step it attempted
                          (tooling/internal failure; distinct from missing inputs)
NOT_APPLICABLE_REASON     explicit supported non-applicability or an explicitly
                          permitted-empty disposition holds (retained reason REQUIRED;
                          one code from the PERMITTED_EMPTY sub-vocabulary below)
```

Unknown reason codes are a serialization error. Extending this vocabulary
requires a reviewed amendment to this document.

### PERMITTED_EMPTY sub-vocabulary (dispositions for explicit empty populations)

```text
NO_ELIGIBLE_SUBJECTS      typed scope correctly resolves to zero subjects under the
                          declared population policy
EXPLICIT_DISPOSITION      a reviewed model-resident or policy disposition declares
                          this obligation not applicable to the resolved scope
```

## State/reason compatibility table (normative)

`reason_codes` is a non-empty array exactly when the row requires it below.
In that case, it carries at least one code from the Reason column. It may also
carry additional **diagnostic codes** from the same finite vocabulary, provided
each is legal for that state (diagnostic rules below). An empty `reason_codes`
array is legal only where the table shows `[]`. Diagnostic detail beyond the
finite vocabulary belongs in a separate `diagnostics` field, never in
`reason_codes`.

| assessment_coverage | evaluation_state | conformance_verdict | reason_codes (required content) | Additional diagnostic codes permitted |
|---|---|---|---|---|
| ASSESSED | COMPLETE | PASS | `[]` | none — a pass carries no reason codes |
| ASSESSED | COMPLETE | FAIL | at least one of REQUIRED_RELATION_MISSING, EXECUTION_FAILED, EVIDENCE_SCOPE_MISMATCH, ACCEPTANCE_AUTHORITY_MISSING, POPULATION_POLICY_VIOLATION | CONTRACT_UNAVAILABLE, BINDING_MISMATCH are NOT permitted here |
| ASSESSED | COMPLETE | NOT_APPLICABLE | exactly one of NOT_APPLICABLE_REASON (with its PERMITTED_EMPTY sub-code in diagnostics) | none |
| ASSESSED | INDETERMINATE | null | at least one of APPLICABILITY_UNRESOLVED, INPUT_UNAVAILABLE, ACCEPTANCE_AUTHORITY_MISSING | OUTSIDE_REQUESTED_SCOPE, NOT_ATTEMPTED, CONTRACT_UNAVAILABLE, STALE_INPUT are NOT permitted |
| ASSESSED | ERROR | null | at least one of INVALID_CONTRACT, BINDING_MISMATCH, SCOPE_RESOLUTION_ERROR, EVALUATOR_FAILURE | INPUT_UNAVAILABLE is NOT permitted here |
| UNASSESSED | null | null | at least one of CONTRACT_UNAVAILABLE, OUTSIDE_REQUESTED_SCOPE, NOT_ATTEMPTED | STALE_INPUT not permitted |

Illegal combinations are rejected at result validation before serialization.

### Distinguishing FAIL vs INDETERMINATE for the acceptance obligation (pilot rule)

The pilot's acceptance obligation (no attributable authorized acceptance
decision exists for the retained 009D campaign) resolves as follows:

- **COMPLETE / FAIL** with `ACCEPTANCE_AUTHORITY_MISSING` when the evaluation
  could establish everything the obligation requires EXCEPT the attributable
  decision. This applies when execution records, tested scope, and acceptance
  records are all available and complete. In that case, the missing element is
  precisely the authorized decision. The obligation is answered: it is not
  satisfied.
- **INDETERMINATE / null** with `ACCEPTANCE_AUTHORITY_MISSING` (plus
  `INPUT_UNAVAILABLE` as a permitted diagnostic) when the evaluation cannot
  establish the evidence basis itself. This applies when required execution or
  acceptance records are unavailable, incomplete, or out of export closure.

The discriminator is **evidence availability**, not severity: authorization
absent + evidence present = FAIL; authorization unprovable + evidence
incomplete = INDETERMINATE. B must encode this rule in the pilot contract's
`attestation_policy_ref` semantics; C implements it as a typed condition, not
special-cased Python.

## Validity rules (from frozen baseline §8, unchanged)

1. `conformance_verdict` is non-null only when `evaluation_state = "COMPLETE"`.
2. `evaluation_state` is null only when `assessment_coverage = "UNASSESSED"`;
   then `conformance_verdict` is null.
3. `ASSESSED` + `ERROR` => verdict null, reasons per the State/reason
   compatibility table (required content row `ERROR`).
4. `ASSESSED` + `INDETERMINATE` => verdict null, reasons per the State/reason
   compatibility table (required content row `INDETERMINATE`).

The State/reason compatibility table above is the **single normative source**
for legal reason combinations. Where any earlier rule text or example appears
to restrict reasons differently, the table governs. This table supersedes
contradictory restatements elsewhere in the repository.
5. `COMPLETE` + `FAIL` is a valid, expected outcome (completed evaluation,
   violated obligation); reasons carry the violated-condition class.
6. `NOT_APPLICABLE` requires a retained reason (explicit supported
   applicability or explicitly permitted-empty policy).
7. An invalid contract that was submitted for validation is an attempted
   evaluation (`ASSESSED`/`ERROR`), never disguised as "no contract".
8. Result-schema validation rejects illegal field combinations BEFORE
   serialization; no client invents interpretation rules.
9. **Obligation prerequisites are not applicability.** If a prerequisite
   obligation fails or is unresolved, each dependent required obligation
   becomes `UNASSESSED`/null/null with reason `NOT_ATTEMPTED`. Each dependent
   obligation is never `NOT_APPLICABLE` and never silently skipped. Each
   dependent obligation also carries a `diagnostics` entry naming the failed
   prerequisite. Dependent children stay individually listed. Aggregate
   coverage is `UNASSESSED` while any required child is unassessed, and known
   child failures remain visible. Only a supported explicit applicability
   expression (typed condition over pinned model/configuration data) can make
   an obligation `NOT_APPLICABLE`.

## Aggregation (unchanged from frozen baseline)

- Return every required unit with its individual fields plus explicit
  assessed/unassessed ID lists and counts. Contract inventories list phases
  with no executable contract (`CONTRACT_UNAVAILABLE`). Those phases never
  disappear from method-level coverage.
- Aggregate `assessment_coverage = ASSESSED` only when every required unit was
  attempted; otherwise `UNASSESSED` (partial assessment shown by lists/counts
  and completed individual results).
- Required units unassessed => aggregate `evaluation_state` and
  `conformance_verdict` are null.
- All required units attempted => aggregate `evaluation_state` precedence:
  `ERROR` (any required child errored) > `INDETERMINATE` (any required child
  indeterminate) > `COMPLETE`.
- Verdict for a COMPLETE aggregate: `FAIL` if any required child fails, and
  `NOT_APPLICABLE` if all required children are explicitly not applicable.
  Otherwise, the verdict is `PASS` when every required child passes or is
  explicitly not applicable.
- An empty assessment inventory is `UNASSESSED`/null/null, not a vacuous pass.
  This differs from a valid obligation whose subject population is empty under
  its explicit population policy.
- Known child failures stay visible in every summary state.

## Readiness (unchanged from frozen baseline)

- `readiness_target` is mandatory inside a readiness block; no global flag.
- Task-entry: READY when that task's prerequisites are established
  (corrective work may be READY while conformance is failing).
- Scoped phase-exit: READY only when all required obligations for the exit
  target are COMPLETE `PASS` or explicitly permitted `NOT_APPLICABLE`, and
  blocking prerequisites are satisfied. Otherwise, readiness is BLOCKED.
- PR-merge readiness: produced only by the delivery projection (Package D);
  a model query cannot grant it.
- Stale inputs are blocking reasons (`STALE_INPUT`), not a third readiness
  value. No requested target => no readiness block.

## Method contract schema spelling (frozen baseline §7, exact fields)

```text
obligation_id            stable explicit identifier, unique in the selected method
phase                    reference to an existing MethodPhase literal
subject_selector         typed selection from the declared evaluation scope
applicability            restricted typed condition over pinned model/configuration data
population_policy        minimum population + explicit permitted-empty disposition
predicate                pinned predicate identifier with declared input/output types
target_filters           typed conditions on returned targets (not on subjects)
cardinality              integer bounds over DISTINCT qualifying targets per applicable subject
required                 whether failure blocks this declared contract scope
evaluation_source        pinned model record | pinned repository artifact | live delivery adapter
attestation_policy_ref   required when acceptance/approval is part of the obligation
claim_boundary           exact claim supported when this obligation passes
```

Status conditions bind to a specific vocabulary and target property. V1 uses
explicit allowed-value membership and rejects unknown values at contract
validation. There is no global ordering, and no example literals are
hard-coded into vocabularies that do not contain them. Predicate
implementations must not hide phase rules or branch on phase numbers (MC-33).

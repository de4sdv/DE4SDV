# Active Authorization Policy: `de4sdv.acceptance.maintainer-decision.v1`

**Status: Active** — activated as written by Orkun Yilmaz, 2026-10-05
(ADR 0019 policy-status amendment). No campaign acceptance exists or is created
by this activation; actual decisions under it belong to the DE4SDV maintainer.

## Identity

```text
policy_id: de4sdv.acceptance.maintainer-decision.v1
status: Active
applies_to: acceptance obligations of deterministic method-conformance
            contracts (attestation_policy_ref references)
```

If an evaluation references a policy identity that cannot resolve to this
definition, that is a **contract validation ERROR** (`INVALID_CONTRACT`), never
INDETERMINATE. Unresolvable cases include an unknown id, an unparseable
definition, or a version mismatch.

## Authority

- Sole decision authority: the DE4SDV maintainer (Orkun Yilmaz) acting in the
  maintainer role established by GOVERNANCE.md/MAINTAINERS.md.
- A decision is attributable only when it names the deciding maintainer and
  the decision date inside the record.

## Accepted outcome (what a decision record must contain)

An acceptable decision record is a committed file under
`docs/acceptance-decisions/` with:

```text
schema: de4sdv.acceptance-decision.v1
policy_id: de4sdv.acceptance.maintainer-decision.v1
decision_id: DEC-<subject>-<seq>          (registered naming-gate prefix)
campaign_scope: increment id + tested-scope fingerprint reference
covered_profiles: [ ... ]                 (enumerated profile identities)
outcome: accepted | rejected              (binary; other literals invalid)
decider: maintainer identity
decision_date: ISO date
supersedes: [ decision_id, ... ]          (optional)
reason: short rationale
```

A record does not count as a decision if any of these holds:

- its `outcome` is neither `accepted` nor `rejected`;
- it lacks `decider` or `decision_date`; or
- it references an unknown campaign scope.

Such a record is invalid. It produces an obligation-level `BINDING_MISMATCH`
diagnostic, not acceptance.

## Evidence binding

A decision binds to the campaign's declared tested scope by referencing the
same fingerprint identity the conformance manifest uses
(`execution_head` + scope fingerprint). It does not restate test results; the
evidence remains the retained records. A decision whose scope reference cannot
be matched to the evaluated campaign's declared tested scope does not cover
it (`EVIDENCE_SCOPE_MISMATCH` diagnostic on the matching attempt).

## Decision-population completeness

- A decision covers **exactly** the profiles enumerated in `covered_profiles`.
- Each profile's acceptance obligation is satisfied only by a covering
  `accepted` decision; profiles outside every decision's enumeration have no
  acceptance.
- If a `rejected` decision covers a profile, that profile's acceptance
  obligation FAILs with the decision as retained reason. A rejection is a
  decision, not an absence.

### Registry completeness (independent of profile completeness)

Two distinct completeness questions must not be conflated:

1. **Profile completeness** — is every profile of the closed universe covered
   by some decision? Answered by enumeration against the declared
   tested-scope manifest.
2. **Registry completeness** — does the evaluated decision registry contain
   every decision that exists? The evaluator cannot prove a negative about
   the world. A decision may exist outside the scanned registry location
   (uncommitted, misfiled, or forgotten).

The registry is the machine-declared location bound by this policy (the
pinned registry path/pattern below, evaluated against the candidate
revision). Registry completeness is an **evaluation precondition**. Per
profile-acceptance obligation, the evaluation asserts that the registry was
scanned completely and successfully. A complete scan requires a bounded
listing, readable records, schema-valid entries, and no traversal truncation.

| Registry scan condition | Consequence for obligation 11 |
|---|---|
| Registry scanned completely; every record schema-valid | Usable result per the disposition mapping below (FAIL where no covering decision exists) |
| Registry location missing, unreadable, or truncated | `ASSESSED`/`INDETERMINATE`/null (`INPUT_UNAVAILABLE`) — no FAIL may be derived from an incompletely scanned registry |
| Any record in the registry fails schema validation | `ASSESSED`/`ERROR`/null (`BINDING_MISMATCH`) naming the invalid record — an invalid record could be the missing decision |
| Registry resolvable and completely scanned, profile uncovered | `ASSESSED`/`COMPLETE`/`FAIL` (`ACCEPTANCE_AUTHORITY_MISSING`) |

A FAIL for an uncovered profile is therefore sound **only under a proven
complete registry scan**. The closed profile universe answers "which profiles
need decisions". The proven-complete registry scan answers "no decision for
them exists in the record".

### Registry binding (machine-declared)

```text
registry_path: docs/acceptance-decisions/
registry_binding: candidate revision (the decision records are evaluated as
                  committed at the evaluated candidate revision)
scan_completeness_assertion: bounded recursive listing of registry_path with
                  zero unreadable files and zero schema-invalid records
```

## Conflict and supersession

- Two or more valid decisions covering the same profile with conflicting
  `outcome` values are **unresolved** unless one explicitly `supersedes` the
  other(s). For an unresolved conflict, the profile's acceptance obligation is
  `ASSESSED`/`INDETERMINATE`/null with `ACCEPTANCE_AUTHORITY_MISSING`. It also
  carries a `diagnostics` entry naming the conflicting decision ids (MC-20: no
  timestamp-based winner). `INDETERMINATE` here is the evaluation state — the
  conflict is a real, completed observation that prevents a verdict.
- A valid `supersedes` edge resolves the conflict in favor of the superseding
  decision.
- Supersession cycles (A supersedes B, B supersedes A) are a policy-integrity
  violation ⇒ obligation `ERROR` (`BINDING_MISMATCH`).

## Disposition mapping (summary for obligation 11)

| Condition | Result |
|---|---|
| Valid `accepted` decision covers the profile | `ASSESSED`/`COMPLETE`/`PASS` |
| Registry proven completely scanned; profile uncovered (incl. valid `rejected`) | `ASSESSED`/`COMPLETE`/`FAIL` (`ACCEPTANCE_AUTHORITY_MISSING`) |
| Conflicting decisions without valid supersession | `ASSESSED`/`INDETERMINATE`/null (`ACCEPTANCE_AUTHORITY_MISSING` + diagnostics) |
| Registry missing, unreadable, or truncated | `ASSESSED`/`INDETERMINATE`/null (`INPUT_UNAVAILABLE`) |
| Record schema-invalid in registry | `ASSESSED`/`ERROR`/null (`BINDING_MISMATCH`) |
| Evidence basis incomplete (records unavailable) | `ASSESSED`/`INDETERMINATE`/null (`ACCEPTANCE_AUTHORITY_MISSING` + `INPUT_UNAVAILABLE`) |
| Policy identity unresolvable | Contract ERROR before evaluation (`INVALID_CONTRACT`) |
| Supersession cycle | `ASSESSED`/`ERROR`/null (`BINDING_MISMATCH`) |

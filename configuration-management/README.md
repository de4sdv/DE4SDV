# Configuration Management

Baselines, change control, versioning, release evidence, and traceability.
Controlled baseline summaries live in [`baseline-register.md`](baseline-register.md),
and individual baseline decision records live under `baselines/`
([ADR 0029](../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md)).

## Baseline scope

DE4SDV baselines should identify which ASELCM layer they primarily concern:

- **System 1 baselines**: configured SDV product-line variants, feature selections,
  product models, architecture variants, interfaces, and variant evidence.
- **System 2 baselines**: engineering environment assets such as SysML v2 models,
  simulation assets, digital-twin definitions, evidence registers, toolchain
  assumptions, and reusable methods.
- **System 3 baselines**: governance, methodology, standards, upstream-reference,
  and toolchain-evolution decisions that shape System 2.

A baseline may span layers, but the affected layer should be explicit.

## Versioning and releases

DE4SDV uses semantic `vMAJOR.MINOR.PATCH` tags. While the project is below
`v1.0.0`, minor releases may change model, API, or workflow contracts; release
notes must call those changes out. Patch releases contain compatible repairs,
documentation corrections, or evidence refreshes that do not redefine the
declared baseline contract.

A GitHub milestone is a planning boundary. It is not a release until a
maintainer publishes a tag and release record for one exact commit.

A production release is different. It deploys one exact `main` commit to the
public services ([release steps](../deployment/README.md#release)). It has no
semantic-version tag, so it is not a versioned release. The
[baseline register](baseline-register.md#production-releases) records every
production release from 2026-10-11 on. A `release-YYYY-MM-DD` tag can mark a
production release. Such a tag is not a semantic-version tag.

A release candidate must include:

1. a closed or release-ready milestone with unresolved work explicitly
   deferred;
2. a row in [`baseline-register.md`](baseline-register.md) identifying the
   exact commit, scope, dependencies, and validation evidence;
3. green public repository, smoke, and project-owned test gates from a clean
   checkout;
4. required privileged SysML validation evidence bound to the same commit; and
5. release notes that distinguish demonstrated, experimental, deferred, and
   not-yet-validated material.

The release maintainer verifies the candidate SHA, creates the annotated tag,
and publishes the release notes. The maintainer also checks that public services
or downloadable artifacts report the same source revision. A tag is never moved
after publication; corrections use a new version.

## Upward architecture review

Before closing an increment, ask whether a common decision now belongs
above the current owner. Follow [rule 18](../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model).
Review the change against the existing system. Do this even if the answer
is to keep the current design.

Add the decision to `baselines/bl-*.md`. Use the lowercase baseline ID as
the filename stem. Start the scope cell in the [register](baseline-register.md)
with the increment ID. Link the record from that cell as shown below.

```text
INC-<SUBJECT>-<SEQ> Control ([record](baselines/bl-<subject>-<seq>.md))
```

Example record excerpt, not a baseline decision:

```markdown
- **Baseline ID:** `BL-<SUBJECT>-<SEQ>`
- **Increment:** `INC-<SUBJECT>-<SEQ>`

## Upward architecture review

| Scope | Path | Decision | Rationale | Stop reason |
| --- | --- | --- | --- | --- |
| Collision response, reference variant | AEBS > ADAS | retain | AEBS owns the request, not vehicle motion | No change to the request interface or authority |
```

Use one row per scope and path. Name the affected configuration or common
scope. List the levels from the current owner to the last level reviewed.
For a change with no architecture impact, name the affected area and explain
why the review stops there. Use a single continuous table with plain text
in each cell. Avoid markup, placeholders and literal pipes. Choose one decision:

- `retain`: keep the current assignments.
- `share`: identify a common provider and its responsibility in the rationale.
- `coordinate`: identify the owner of the common decision and its authority.
- `defer GAP-<SUBJECT>-<SEQ>`: cite a deferred model gap.
  State who will resolve it and when to review it again.

`python scripts/check_repo.py` rejects missing or mismatched records and
incomplete decision tables. It checks the gap ID format, not gap resolution.
The seven historical records before rule 18 need no retrospective decision.
Production releases are separate. A reviewer checks the path, configuration,
gap link and rationale. The check cannot detect an unrecorded GitHub closure.

## Change-control expectation

Changes should preserve traceability from:

1. the System 3 decision or issue that motivates the change;
2. the System 2 engineering asset or process being changed; and
3. the System 1 feature, product-line asset, variant, or assurance concern being
   managed.

See [`../ROADMAP.md`](../ROADMAP.md) for the current release gate. No baseline
or release is evidence of certification or homologation by itself.

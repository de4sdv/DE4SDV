# DE4SDV Tailoring of SYSMOD SysML v2

## Tailoring principle

DE4SDV consumes the exact-pinned SYSMOD Sysand package through a narrow local
adapter. Package consumption does not mean implementing the upstream method
wholesale.

The rule is:

```text
Resolve the exact upstream package
  -> expose selected definitions through DE4SDV_SYSMODAdapter
  -> adapt them through DE4SDV method packages
  -> extend only where DE4SDV needs SDV product-line, evidence, governance, or open-source workflow semantics
  -> keep the source mapping and tailoring rationale explicit
```

Conceptually:

```text
MBSE4U SYSMOD Sysand package
  -> exact-pinned external definitions
DE4SDV_SYSMODAdapter
  -> controlled requirement and use-case seams
DE4SDV method packages
  -> selectively adapted problem-statement, context, stakeholder, concern, viewpoint, and traceability concepts
DE4SDV model packages
  -> project-specific context, requirements, architecture, variability, and assurance views
```

This avoids two bad outcomes:

- inventing an incompatible DE4SDV-only method vocabulary when a useful external pattern exists;
- leaking an external namespace and its project-root assumptions across the model.

## Current local method packages

Current DE4SDV method packages live under:

```text
textual-notation-of-model/packages/methods/de4sdv/
```

| Package | Purpose | Source relationship |
|---|---|---|
| `DE4SDV_SYSMODAdapter` | Defines the sole upstream import boundary and selected DE4SDV-owned seams. | Exact package dependency; no vendored source. |
| `DE4SDV_IncrementGovernance` | Defines increment episodes, framing items, lifecycle decisions, gaps, ADRs, `SystemLayer` tags, and `DE4SDVEvidenceBaseline`. | DE4SDV-owned governance kernel. |
| `DE4SDV_RequirementsKernel` | Defines `ProblemStatement`, stakeholder needs, requirement candidates, evidence contracts, and regulatory constraints. | DE4SDV-owned adaptation specializing `DE4SDV_SYSMODAdapter`. |
| `DE4SDV_AssuranceVocabulary` | Defines `AssuranceClaim`, `AssuranceArgument`, and `AssuranceCounterClaim` items outside the requirement lineage. | DE4SDV-owned assurance vocabulary. |
| `DE4SDV_Stakeholders` | Defines reusable stakeholder role part definitions. | DE4SDV-owned roles; deferred upstream stakeholder seam is not declared. |
| `DE4SDV_MethodViewpoints` | Defines DE4SDV-specific governance concerns and viewpoints with no SAF equivalent. | DE4SDV-owned; SAF definitions remain in `SAF_Viewpoints`. |
| `DE4SDV_MethodProcess` | Models engineering Phases 1 to 10, SAF domain assignment, view publication, trace chain, and recurring controls ([ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md)). | DE4SDV-owned process; not replaced or reordered by the package. |
| `DE4SDV_ProductLine` | Defines product-line, feature/common-capability and configuration semantics. | DE4SDV-owned extension outside the first adapter scope. |
| `DE4SDV_ProductLineDerivation` | Defines derivation and projection metadata for feature models and configurations: `DerivedVariation`, `DerivationRule`, `DerivedVariantBinding`, `ProductModelProjection`, `ProductModelProjectionName`, and `UnassignedBindingTime` ([ADR 0022](../../docs/architecture-decisions/0022-adopt-pleml-as-product-line-authority.md), [ADR 0027](../../docs/architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)). | DE4SDV-owned; only the PLEML feature models and their configurations apply it. |
| `DE4SDV_OperationalContext` | Defines reusable operational actors and context semantics. | DE4SDV-owned; operational artifacts provide rationale for later functional architecture. |

## Adoption rule

A new external method concept may enter DE4SDV only when the PR states:

1. source concept or pattern;
2. DE4SDV construct being added;
3. reason DE4SDV needs it now;
4. tailoring or extension from the source;
5. explicit non-claims, such as “not a full upstream implementation” or “not compliance evidence”.

## Relationship to SAF

DE4SDV uses the GfSE System Architecture Framework as an architecture
description framework. Its [viewpoint grid](saf-viewpoint-map.md#domain-mapping)
classifies viewpoints, not steps in this method:

```text
SAF viewpoint / concern framing
  -> identifies stakeholder concern and required view
Selected SYSMOD architecture artifact or method pattern
  -> provides method/model structure where useful
DE4SDV method package
  -> adapts the pattern for SDV product-line assurance and open-source governance
DE4SDV artifact
  -> implements it in Markdown, YAML, and/or SysML v2 textual notation
```

Example:

```text
SYSMOD problem-statement pattern
  -> DE4SDV_RequirementsKernel::ProblemStatement
  -> AEBS needs/requirements system context
```

SAF domains and SYSMOD architecture artifacts are independent dimensions:

- Operational-domain scenarios, needs, and capabilities provide rationale for
  functional architecture; they are not aliases for functional architecture.
- Functional architecture and logical architecture are
  distinct artifact kinds in the Conceptual Domain.
- Concrete product/implementation architecture is exposed through Physical-
  domain viewpoints.
- A SYSMOD product architecture is not a DE4SDV configured member product.

The adapter must preserve trace relationships between these artifacts instead
of creating semantic aliases between their labels.

## Guardrails

- Keep method packages small and reviewable.
- Do not claim that DE4SDV implements full SYSMOD unless the project explicitly decides that and validates the upstream dependency/toolchain.
- Keep every `SYSMOD` import inside `DE4SDV_SYSMODAdapter`.
- Do not vendor package source; resolve it with `sysand sync` from the exact lock.
- Do not specialize `Project`, `AIProject`, or requirement-boilerplate
  constraints without a separate decision and upstream review.
- Preserve traceability from stakeholder concerns to needs, requirements, model elements, evidence, and baselines.
- Do not claim certification or homologation compliance from the presence of model artifacts alone.
- Upgrade the exact package constraint and lock file together; validate the same
  commit before readiness claims.

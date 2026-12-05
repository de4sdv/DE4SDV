# ADR 0009: Adopt the ODE4HERA requirements-management attribute library as a Sysand dependency

## Status

Accepted (adopted with the 2026-08 amendment below: verification-planning attributes)

**Amendment (2026-08):** the adopted attribute set is extended with the
library's verification-planning attributes — `verificationMethod` (NRM A8)
and `verificationStatus` via the `VVStatus` enum (NRM A13+A14) — so each
requirement usage carries its planned verification method and status natively
in the model. The pilot YAML files no longer duplicate `method` or
`evidence_status` columns; they retain criterion gaps and evidence artifact
locations. `verificationMethod` is typed upstream as `String[0..1]`; DE4SDV
populates it with the standard `VerificationMethodKind` vocabulary
(`inspect`, `demo`, `test`, `analyze`) and enforces that vocabulary by test
until an upstream enum-typed attribute exists. Adoption began with the AEBS
needs/requirements slice; other slices follow the same pattern on touch.

## Context

The DE4SDV needs/requirements corpus (AEBS INC-AEBS-003, AEBS-010, middleware
INC-MW-004/005) carries its expression attributes as prose inside doc
comments: status words ("draft", "candidate"), rationale, and source
references are free text that the viewer extracts heuristically and reviewers
read by eye. The INCOSE Guide to Writing Requirements and the Needs and
Requirements Manual both make an expression more than its statement: source
traces, rationale, owner, status, and version attributes are part of the
controlled record.

The ODE4HERA project (DLR Institute of System Architectures in Aeronautics)
publishes an MIT-licensed SysML v2 library that models exactly this attribute
catalog — the NRM Chapter 15 attributes A1–A49 — as native SysML v2
definitions, and distributes it as the Sysand package
`ode4hera/requirements-management` (v2.0.1 at the time of writing). Its
specialization root (`NeedsRequirementsAttributes :> ProvenanceAttributes`)
and DE4SDV's existing method context (`RequirementCandidate :>
SYSMODRequirementBase`) graft onto the same SYSMOD seam, so the two libraries
compose rather than compete.

The library's own tailoring matches DE4SDV practice: it drops roughly twenty
of the 49 attributes as "semantically covered" (trace-to-parent by derivation
dependencies, stakeholders by links, identifier/name by model names), the
same tailoring logic DE4SDV applied in its GtWR-aligned quality gate.

DE4SDV already has the consumption pattern and toolchain in place: ADR 0007
pins SYSMOD 5.1.1 as a Sysand dependency behind a DE4SDV-owned adapter, and
Sysand 0.2.1 with a committed lockfile is the established acquisition path.

## Decision

DE4SDV will:

1. consume `ode4hera/requirements-management` as a Sysand dependency with an
   exact version constraint, committed lockfile, and untracked package source;
2. confine upstream imports to `DE4SDV_MethodContext`, extending the existing
   adapter boundary rather than creating a second one;
3. adopt the scoped attribute set: `rationale` (A1), `source` (A3), `status`
   (A30 via the `ReqStatus` enum), and the authoring-provenance attributes
   (`owner`, `version`, `createdBy`, date attributes) where a record needs
   them;
4. migrate existing status words ("draft", "candidate") to `ReqStatus` enum
   values in the needs/requirements slices;
5. keep the viewer's ID/status extraction working, reading the structured
   attribute where present and falling back to doc text during migration; and
6. record the adoption as a controlled change to the draft baselines, not a
   silent rewrite.

> Note (2026-12-03): item 2 above names `DE4SDV_MethodContext`, which
> [ADR 0028](0028-slim-method-kernel-to-normative-structural-discovery.md)
> split into three packages. The upstream library imports sit in
> `DE4SDV_SYSMODAdapter` (`de4sdv_sysmod_adapter.sysml`), as they did on
> `main`. The decision text is unchanged.

The decision does **not** adopt `ReqPriority` (no DE4SDV priority semantics
exist yet), `ReqImplementationStatus` (overlaps with evidence-slice
realization status; adopting it now would invite overclaim), or any
product-line applicability attribute (the upstream library explicitly does
not cover NRM A41–A49).

## Product-line gap and upstream contribution

NRM attributes A41–A49 (Applicability/Reuse, Product Lines) are explicitly
out of scope for the upstream library. For a software-defined-vehicle
*product line*, per-record applicability (common capability vs. member-product
variant scope) is a first-class concern DE4SDV currently carries in prose. We
intend to raise this with the upstream maintainers — proposing a
product-line-applicability extension for a future upstream version rather
than forking privately. Until that lands, DE4SDV keeps its own
`applicability` convention.

**Note (2026-11-12), which records what happened. The decision is unchanged;
the plan in the paragraph above is dropped:** DE4SDV raised this on 2026-08-29
in [issue 4 of the library's repository](https://github.com/ode4hera/SysML-v2-Requirements-Management/issues/4).
A collaborator of that repository answered on 2026-09-04: contributions for
product-line attributes are welcome, the maintainers do not plan the work
themselves, and a pull request is invited.

DE4SDV needs no such attribute. On 2026-10-21 the owner decided that a
requirement varies with the features that bring its system of interest into a
member product, as links the model already has state. A requirement without
such a link is common to every member product. Rule 5 of the
[increment workflow](../../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model)
states the rule, and says that no check reads these links yet. No requirement
carries a field or an attribute for product-line applicability.

> Note (2026-11-15): under
> [ADR 0027](0027-bind-varying-elements-in-the-feature-models.md), one link
> in the feature-model document binds a varying element to its feature, and
> the configuration evaluator reads it. Until the evaluator change lands and
> the existing links have moved, the dependency form of rule 5 governs, and no
> check reads it. No requirement carries a field or an attribute for
> product-line applicability, as before. The decision text is unchanged.

On 2026-11-12 DE4SDV [withdrew the proposal](https://github.com/ode4hera/SysML-v2-Requirements-Management/issues/4#issuecomment-6832007212)
in that issue and closed it. The message says that the model already states
the product-line information. It shows the dependency that DE4SDV uses and the
form of the PLEML drone example, and it corrects one name in the issue text.
It asks for nothing, and it does not claim that the maintainers agree.

A collaborator reopened the issue the same day and asked whether DE4SDV wants
to record this in the library's list of the attributes it does not model.
DE4SDV [sent a wording](https://github.com/ode4hera/SysML-v2-Requirements-Management/issues/4#issuecomment-6836359535)
for the product-line attributes and asked the collaborator to add it. The
wording leaves the applicability and reuse attributes as they are: DE4SDV did
not examine them. DE4SDV sent no pull request. This record does not follow
replies.

## Consequences

- Attribute data becomes structured and machine-checkable; the requirements
  browser can filter/sort by real status values instead of parsing prose.
- Package acquisition is reproducible and not vendored; upstream upgrades
  become explicit dependency-review events like ADR 0007.
- The method context gains a narrow upstream import surface; feature packages
  remain untouched.
- Status migration touches draft baselines; the change is recorded through
  the normal review path with validation evidence.
- Some attribute values (owner, approval dates) are low-value for a small
  open-source project where git provides provenance; we adopt them
  opportunistically rather than mandating population.
- Risk: upstream is young (v2.x, small user base). The exact-pin and adapter
  boundary contain this; a defect means a pin review, not a rewrite.

## Non-decisions

- Whether DE4SDV should publish its own requirements-management extensions as
  a separate Sysand package (deferred until the upstream product-line
  discussion matures).
- Whether `ReqPriority` or `ReqImplementationStatus` should be adopted later.
- Any change to the DE4SDV increment workflow, SYSMOD adapter seams, or SAF
  viewpoint organization.

## Links

- Upstream repository:
  https://github.com/ode4hera/SysML-v2-Requirements-Management
- Sysand package: https://sysand.com/projects/ode4hera/requirements-management/
- ADR 0007 (SYSMOD Sysand dependency — the adapter precedent)
- ADR 0002 (SYSMOD adoption as modeling reference)
- DE4SDV requirements QA gate PR and its GtWR v4 alignment

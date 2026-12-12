# SYSMOD SysML v2 Review Checklist

Use this checklist for future contributions that adopt or extend the SYSMOD SysML v2 methodology in DE4SDV.

## Upstream and license

- [ ] The upstream source repository and commit are identified.
- [ ] Apache-2.0 attribution is preserved when upstream content is copied or vendored.
- [ ] Modified upstream-derived files carry a clear modification notice.
- [ ] No upstream alpha-stage content is presented as a stable standard dependency.

## Method alignment

- [ ] The contribution states which SYSMOD concept is being used or specialized.
- [ ] The contribution avoids redefining upstream concepts unnecessarily.
- [ ] DE4SDV-specific concepts are placed in a tailoring layer or project-specific artifact.
- [ ] Each view identifies the stakeholder, concern and entity of interest. Its viewpoint frames the concern.
- [ ] Check the [SAF domain and aspect](saf-viewpoint-map.md#domain-mapping) against the question, not the folder or decomposition level.
- [ ] Review each view component against its model kind or legend. Can a reviewer answer the question from what the view shows?
- [ ] Check correspondences between views, including shared roles and allocations. Record inconsistencies, decisions and their rationale.
- [ ] For a new local operating situation, explain why the parent scenario does not suffice and how the two relate.

## SysML v2 modeling quality

- [ ] The System of Interest boundary is explicit for context-related changes.
- [ ] Actors, external systems, interfaces, and flows are named consistently.
- [ ] Requirements or concerns have traceability to source statements where practical.
- [ ] Product-line variability, evidence, and baseline impacts are identified when relevant.
- [ ] Syntax has been checked with the chosen SysML v2 tooling when executable model files are changed.

## System-to-software signal mapping

- [ ] Every applicable logical or semantic information item crossing into a software, service, topic, API, or physical interface has a stable mapping record of its own. The Method Check counts one mapping per realized logical element, so an item without its own record is for this review to find.
- [ ] A crossing is a physical element realizing a logical element with a directed-feature port. Each crossing has a `SystemToSoftwareSignalMappingCandidate` allocation in an increment package from each realized logical element. Its `LogicalToSoftwareSignalMappingRecord` records a disposition, owner, and next action ([increment workflow rule 13](increment-workflow.md); advisory Method Check).
- [ ] The record's short name is the mapping ID, and the mapping's source end gives the source. Its target, typed ports, and connections give the adapter endpoints and direction. Its contract fields name the message, field, and further contracts with units/types and the transformation or state rule.
- [ ] Vehicle signals are VSS-typed at the phase 8 port entering the software contract via COVESA VSS or a `DE4SDV_VSS_Extensions` candidate with `@VssSignalMetadata`. Phase 6 and phase 7 items carry no VSS type. Records for other items state `semanticSource`; a VSS path in a doc or string does not count.
- [ ] Exact, candidate, deferred, and not-applicable mappings are distinguished. A not-applicable record states why in `evidenceOrGap`, including power or other non-information crossings. A generic dependency or same-name element is not treated as field-level traceability.
- [ ] What each stated `owner`, `nextAction`, `semanticSource` and `evidenceOrGap` says is right: the Method Check only sees that it is stated, not a placeholder or TBD.
- [ ] Each candidate or deferred mapping names its open gap, owner/next action, and planned verification or evidence.
- [ ] The mapping does not duplicate executable `.proto`, `.vsidl`, implementation, test, or runtime evidence artifacts.

## Contribution scope

- [ ] The contribution size is declared as XS, S, M, or L.
- [ ] The change is small enough to review without needing unrelated architecture decisions.
- [ ] Documentation and model artifacts agree with each other.
- [ ] Repository tree and navigation files are updated when new files are added.

## Guardrails

- [ ] The contribution does not make certification or regulatory approval claims.
- [ ] External OSS/toolchain assets are not represented as DE4SDV-governed unless that governance is explicit.
- [ ] No secrets, credentials, tokens, or private endpoint details are introduced.

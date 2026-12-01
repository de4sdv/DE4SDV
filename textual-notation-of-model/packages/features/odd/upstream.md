# Operational Design Domain (ODD): upstream provenance

This record lists the public standards and research papers that `INC-ODD-001`
reads. They inform the Operational Domain (OD) taxonomy, restrictive ODD
specification, ASAM OpenODD 1.0.0 projection boundary and runtime ODD
monitoring framing. DE4SDV vendors no upstream standard text or
implementation. Every source here serves as engineering provenance only, never
as safety, SOTIF or compliance evidence.

## Driver-assistance and simulation baseline

`INC-ODD-001` builds on the `INC-DRIVING-002` camera-only driver-assistance
candidate, Eclipse S-CORE path, AAOS SDV warning boundary and CARLA
`Town06_Opt` highway bench. The [driving upstream record](../driving/upstream.md)
and [`UPSTREAM.md`](../../../../UPSTREAM.md) record the pinned upstream
repositories and revisions for VisionPilot, CARLA, Eclipse S-CORE and AAOS
SDV. Phase 0 of `INC-ODD-001` adds no new upstream software repository
dependency.

## Standards referenced as taxonomy and terminology provenance

Read for the framing of `INC-ODD-001` on 2026-12-01.

- [ISO 34503:2023](https://www.iso.org/standard/78952.html) — Road vehicles —
  Test scenarios for automated driving systems — Specification for operational
  design domain. Supports: three-branch OD taxonomy (scenery, environmental
  conditions and dynamic elements) and permissive versus restrictive ODD
  specifications. Does not support: any compliance, homologation or
  completeness claim for DE4SDV models.
- [ASAM OpenODD 1.0.0](https://www.asam.net/standards/detail/openodd/) —
  Standardized machine-readable Operational Design Domain concept, UML domain
  model and YAML or JSON exchange format. Supports: keeping SysML v2 as the
  single authoritative source and projecting a bounded machine-readable OpenODD
  artifact deterministically. Does not support: full schema coverage or tool
  conformance claims.
- [ISO 21448:2022](https://www.iso.org/standard/77490.html) — Road vehicles —
  Safety of the intended functionality (SOTIF), and
  [ISO/PAS 8800:2024](https://www.iso.org/standard/83303.html) — Road vehicles
  — Safety and artificial intelligence. Supports: separating triggering
  conditions, external ODD boundaries and runtime monitoring from hardware
  fault assumptions. Does not support: any SOTIF or AI safety argument or
  compliance claim.

## Research literature read for framing

Read for the framing of `INC-ODD-001` on 2026-12-01. Each entry states what it
informs in DE4SDV and what it does not support.

- Ali Shakeri (2024), *Formalization of Operational Domain and Operational
  Design Domain for Automated Vehicles*,
  [arXiv:2408.14481](https://arxiv.org/abs/2408.14481). Informs: explicit
  separation of OD, ODD, finite ODD specification and runtime Current
  Operational Domain (COD). Defines runtime monitoring as evaluating the
  specification over observed COD.
- Martin Skoglund, Fredrik Warg, Anders Thorsén, Hans Hansson and Sasikumar
  Punnekkat (2025), *Formalizing Operational Design Domains with the Pkl
  Language*, IEEE IV 2025 /
  [arXiv:2509.02221](https://arxiv.org/abs/2509.02221). Informs: preferring
  restrictive (closed-world) ODD specifications, type-checked authoring and
  deterministic OpenODD projection while keeping native MBSE traceability in
  SysML v2.
- Mathieu Dario, Florent Chenevier, Kévin Delmas, Joris Guérin and Jérémie
  Guiochet (2026), *Unifying Runtime Monitoring Approaches for Safety-Critical
  Machine Learning: Application to Vision-Based Landing*,
  [arXiv:2604.26411](https://arxiv.org/abs/2604.26411). Informs: strict
  separation between external ODD monitoring, ML out-of-distribution (OOD)
  monitoring and internal out-of-model-scope (OMS) monitoring. Keeps OOD and
  OMS out of scope for `INC-ODD-001`.
- Stefan Brunner, Monika Reif and Stefan Leue (2026), *Operationalizing ODDs
  for Runtime Assurance of Safety-Critical AI Systems*, SAFECOMP 2026 /
  [HAL hal-05752126](https://hal.science/hal-05752126). Informs: turning
  declarative ODD predicates into a deterministic runtime observer state
  machine with fail-closed behavior on unknown or stale inputs.
- Magnus Gyllenhammar et al. (2020), *Towards an Operational Design Domain That
  Supports the Safety Argumentation of an Automated Driving System*, ERTS 2020
  / [HAL hal-02456077](https://hal.science/hal-02456077). Informs: declaring an
  observability source and exit-handling strategy per operating condition, and
  separating external operating conditions from internal health preconditions.
- Gereon Weiss, Marc Zeller, Hannes Schoenhaar, Christian Drabek and Andreas
  Kreutz (2024), *Approach for Argumenting Safety on Basis of an Operational
  Design Domain*, IEEE/ACM CAIN 2024 /
  [Fraunhofer Publica](https://www.publica.fraunhofer.de/entities/publication/585aa5be-c408-410a-8bf8-d567ea37ae49).
  Informs: structuring modular operating conditions as a reusable product-line
  engineering axis.
- Chaitanya Shinde, Hadi Hajieghrary and Miguel Hurtado (2026), *From
  Operational Design Domain to Action: A Systematic Behavioral Taxonomy for
  Autonomous Driving*, [arXiv:2608.08941](https://arxiv.org/abs/2608.08941).
  Informs: pairing ODD bounds with behavioral scenarios to derive in-ODD,
  pre-activation inhibition and boundary-exit test families.
- Maike Scholtes et al. (2021), *6-Layer Model for a Structured Description and
  Categorization of Urban Traffic and Environment*, IEEE Access 2021 /
  [arXiv:2012.06319](https://arxiv.org/abs/2012.06319). Informs: structured
  layering of scenery, environment and dynamic traffic elements in highway
  scenarios.
- Philip Koopman and Frank Fratrik (2019), *How Many Operational Design
  Domains, Objects, and Events?*, SafeAI@AAAI 2019 /
  [CEUR-WS Vol-2301 paper 6](https://ceur-ws.org/Vol-2301/paper_6.pdf).
  Informs: making edge-case physical environment assumptions explicit instead
  of leaving them implicit.
- Morayo Adedjouma et al. (2024), *Defining Operational Design Domain for
  Autonomous Systems: A Domain-Agnostic and Risk-Based Approach*, IEEE SoSE
  2024 / [HAL hal-04613329](https://hal.science/hal-04613329). Informs:
  scoping, initializing and consolidating ODD boundaries with explicit
  rationale.

## Upstream contact

DE4SDV has contacted no standards body, paper author or upstream software
maintainer about `INC-ODD-001`. DE4SDV asserts no endorsement, review or rights
clearance by any external author or organization.

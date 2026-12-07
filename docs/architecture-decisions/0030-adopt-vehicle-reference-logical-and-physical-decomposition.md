# ADR 0030: Adopt a vehicle reference logical and physical decomposition

## Status

Accepted

Proposed and ratified on 2026-12-07 with PR #669, refining the living
`shared-assets/` folder and vehicle-root structure established by
[ADR 0029](0029-adopt-living-shared-assets-and-full-pleml-mbple.md).

## Context

ADR 0029 established `textual-notation-of-model/packages/shared-assets/` as the
living 150% System 1 model tree and defined `shared-assets/vehicle/` as the
top-level vehicle root.

Initial consolidation exposed two structural issues in a flat domain list
(`sensing`, `driving`, `odd`, `hmi`, `ee-vehicle-network`, `middleware`,
`platform-stack`):

1. **Mixed hierarchy levels:** Vehicle sensing, driving functions (AEBS,
   closed-loop driving, driver assistance), and ODD monitoring are Level 3
   components of one **ADAS/AD** vehicle subsystem, not Level 2 peers next to
   **HMI/Cockpit**.
2. **Mixed abstraction views:** Composing physical/technical realization
   infrastructure (`SDVPlatformStack`, operating systems, hypervisors,
   middleware, compute targets, and E/E network hardware) directly as sibling
   parts inside a logical vehicle tree blurs the boundary between
   hardware-agnostic logical architecture (SAF Conceptual Domain) and physical
   realization (SAF Physical Domain).

Automotive reference architectures, RFLP/SPES modeling practice, SAF, and
COVESA VSS (adopted in ADR 0003 and ADR 0008) keep coarse, hardware-agnostic
vehicle domains separate from the physical E/E and software-platform realization
substrate, linking the two views through explicit allocation.

## Decision

DE4SDV adopts a three-level **Logical Reference Architecture** hierarchy with
strict separation from the **SAF Physical Domain** discipline-realization root:

1. **Separate Logical and Physical vehicle roots under `packages/shared-assets/vehicle/`:**
   - `VehicleLogicalSystem` is the **Level 1 Logical Reference Architecture
     root** (SAF Conceptual Domain). It composes only Level 2 hardware- and
     platform-agnostic logical vehicle domains (`<Domain>LogicalSystem`). It
     never composes operating systems, hypervisors, middleware implementations,
     compute nodes, execution environments, or physical E/E hardware.
   - `VehiclePhysicalSystem` is the **SAF Physical Domain vehicle root**
     assembling [ADR 0028](0028-slim-method-kernel-to-normative-structural-discovery.md)-anchored
     discipline realizations:
     - `#PhysicalEERealization` roots (`<Domain>EERealization`) for E/E
       hardware, compute nodes, physical sensors/actuators, and vehicle
       networks;
     - `#PhysicalSoftwareRealization` roots (`<Domain>SoftwareRealization`) for
       software components, operating systems, hypervisors, middleware, and
       execution runtimes;
     - extensible to `#PhysicalMechanicalRealization` once mechanical structures
       enter model scope.
     Both E/E and Software are peer engineering disciplines inside the SAF
     Physical Domain; bare `*Physical` or `*PhysicalSystem` suffixes must not be
     used as a synonym for E/E hardware next to Software.
   - **Transitional mixed-layer assets:** `SDVPlatformStack`,
     `VehicleSensingAssembly`, and `VehicleTargetExecutionEnvironment` remain
     composed directly on `VehiclePhysicalSystem` as transitional mixed-layer
     assets because each still combines hardware/ECU/sensor boundaries with
     OS/middleware/perception-software layers. Each stays explicitly tracked as
     transitional until split into pure `#PhysicalEERealization` and
     `#PhysicalSoftwareRealization` assets during `platform-stack` and
     `adas-ad` consolidation; they must not be falsely nested inside an E/E
     wrapper while they still carry software concerns.
   - Logical elements in `VehicleLogicalSystem` map to physical discipline
     realizations in `VehiclePhysicalSystem` through SysML `allocate`
     relationships rather than mixed composition. Software placement onto
     vehicle compute nodes uses `SoftwareToNodeAssignment` from
     `#PhysicalSoftwareRealization` parts to `ComputeNode` usages inside
     `#PhysicalEERealization`.
   - `VehicleRequirements` targets `VehicleLogicalSystem` as its subject.
     It holds whole-vehicle cross-domain requirements and composes Level 2
     subsystem requirement specifications while each domain keeps owning its own
     needs and requirements in its own folder.

2. **Adopt L1 → L2 → L3 as the Logical Reference Architecture hierarchy before the Physical handoff:**
   - **Level 1 — Logical Vehicle Root:** `VehicleLogicalSystem` (SAF Conceptual
     Domain), paired across the logical-to-physical `allocate` boundary with the
     SAF Physical Domain vehicle root `VehiclePhysicalSystem`.
   - **Level 2 — Logical Vehicle Domains (Subsystems):** coarse,
     generation-stable functional domains:
     - **Active today:**
       - `ADAS/AD` (`packages/shared-assets/adas-ad/`): automated driving, active
         safety, sensing/perception, and operational design domain supervision.
       - `HMI / Cockpit` (`packages/shared-assets/hmi/`): occupant display and
         human-machine interaction.
       - `Vehicle Base Services` (technology-neutral logical communication,
         signal translation, time synchronization, diagnostics, and lifecycle
         coordination — owned alongside E/E and platform domains, realized in
         Physical by `#PhysicalEERealization` network hardware and
         `#PhysicalSoftwareRealization` middleware/HAL stacks).
     - **Reference domains deferred until modeled:**
       - `Drive / Vehicle Motion` (propulsion, braking, steering motion control
         beyond the current E/E actuation boundary);
       - `Energy / Power` (high-voltage energy storage, charging, thermal);
       - `Body / Comfort` (doors, lighting, cabin climate, access);
       - `Connectivity / V2X` (off-board telematics, V2X, cloud pipelines).
   - **Level 3 — Logical Components / Function Groups:** white-box decomposition
     inside each Level 2 domain. Under `ADAS/AD`, Level 3 components include
     **Vehicle Sensing**, **Driving Functions** (AEBS, Closed-Loop Driving,
     Driver Assistance), and **ODD Monitoring**.
   - **Level 4 — Leaf Logical Elements (optional, inside Level 3):** fine-grained
     logical responsibilities that allocate directly to Physical E/E or
     Software realization elements. No deeper logical tier is added.

3. **Keep repository folders aligned with engineering ownership without empty stubs (ADR 0021):**
   - `packages/shared-assets/` contains folders only for active domains with
     real modeled assets:
     - `vehicle/` — Level 1 `VehicleLogicalSystem`, SAF Physical Domain root
       `VehiclePhysicalSystem`, and `VehicleRequirements`.
     - `adas-ad/` — Level 2 ADAS/AD logical domain (including Level 3 sensing,
       driving/AEBS, and ODD monitoring), its discipline realizations, and
       transitional `VehicleSensingAssembly` until split into pure E/E sensors
       vs perception software.
     - `hmi/` — Level 2 HMI/Cockpit logical domain and its realizations.
     - `ee-vehicle-network/` — technology-neutral logical vehicle-network
       transport/time-sync services (`#LogicalArchitecture`), E/E topology and
       compute nodes (`#PhysicalEERealization`), and embedded HAL/gateway
       software (`#PhysicalSoftwareRealization`).
     - `platform-stack/` — transitional `SDVPlatformStack` and
       `VehicleTargetExecutionEnvironment` (to split into pure E/E compute
       hardware vs OS/hypervisor/middleware software realizations) and logical
       cross-cutting base services.
     - `verification/` — System 2 reusable verification cases (`VC-*`),
       simulation deployments, and engineering visualization benches (strictly
       isolated from System 1).
   - Deferred Level 2 domains (`Drive / Vehicle Motion`, `Energy / Power`,
     `Body / Comfort`, `Connectivity / V2X`) are **not** given empty stub
     folders or empty placeholder parts in `VehicleLogicalSystem` until real
     needs, requirements, or interface contracts exist for them (ADR 0021).

## Consequences

### Positive

- Preserves clean SAF Conceptual (Logical) vs Physical separation at the top of
  the vehicle model, preventing OS/hypervisor/ECU concepts from leaking into
  logical vehicle architecture.
- Groups `sensing`, `driving`/AEBS, and `odd` at their true Level 3 granularity
  under one Level 2 `ADAS/AD` subsystem instead of flattening them into peer
  vehicle domains.
- Aligns DE4SDV's logical domain boundaries with COVESA VSS branches and
  standard automotive OEM reference architectures while keeping repository
  folders free of speculative empty stubs.
- Reduces forward consolidation from five fragmented feature PRs to four
  coherent domain PRs (`ee-vehicle-network`, `platform-stack`, `adas-ad`,
  `hmi`).

### Negative and tradeoffs

- Contributors must keep logical service declarations (e.g., `SignalTranslator`,
  `CommandCarrier`, `ClockSynchronizer`) distinct from their physical E/E and
  middleware realizations (`Ethernet`, `CAN FD`, `AAOS SDV`, `Eclipse S-CORE`)
  and link them with `allocate`.
- Existing `packages/architecture/sdv_platform_stack.sysml` and
  `execution_environments.sysml` remain in place until the unified PLEML receipt
  cut moves them into `packages/shared-assets/platform-stack/`.

## Non-decisions

- Does not invent requirements, interfaces, or empty SysML packages for deferred
  domains (`Drive / Vehicle Motion`, `Energy / Power`, `Body / Comfort`,
  `Connectivity / V2X`).
- Does not change PLEML feature-model syntax, ADR 0027 binding placement, or
  System 1 / System 2 isolation rules.

## Links

- [ADR 0003: Package COVESA VSS as a draft SysML v2 library](0003-package-covesa-vss-as-sysmlv2-library.md)
- [ADR 0004: Adopt ASELCM three-system framing for DE4SDV](0004-adopt-aselcm-three-system-framing.md)
- [ADR 0021: Model elements earn their place](0021-make-model-elements-earn-their-place.md)
- [ADR 0028: Slim the method kernel to normative structural discovery](0028-slim-method-kernel-to-normative-structural-discovery.md)
- [ADR 0029: Adopt living 150% shared assets and full PLEML-based MBPLE](0029-adopt-living-shared-assets-and-full-pleml-mbple.md)
- [MBPLE & shared-assets consolidation plan](../plans/2026-12-07-mbple-pleml-shared-assets-cleanup.md)

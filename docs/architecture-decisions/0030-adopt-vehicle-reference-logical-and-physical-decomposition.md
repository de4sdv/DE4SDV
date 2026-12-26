# ADR 0030: Adopt a vehicle reference logical and physical decomposition

## Status

Accepted

Proposed and ratified on 2026-12-07 with PR #669, refining the living
`shared-assets/` folder and vehicle-root structure established by
[ADR 0029](0029-adopt-living-shared-assets-and-full-pleml-mbple.md).
Amended on 2026-12-09 to codify the orthogonal `Layers × Levels` matrix,
central/zonal single-E/E-topology physical architecture, structural
integration-root detection, connected multi-tree PLEML `1.1.1` compute
grouping, package-level `require` composition, and the `platform-software/`
folder boundary.

### Viewpoint selection and decomposition

**Clarification proposed on 2026-12-12.** Use the following interpretation of
decision 2 for new work. The original wording below records the earlier
decision. The vehicle breakdown and asset ownership do not change.

- **Engineering questions × decomposition levels** is the DE4SDV checklist.
  For each system of interest, consider operation, requirements, functions,
  logical structure and physical realization (O/R/F/L/P). This applies at
  vehicle, subsystem and component level. Create only the views and files
  needed to answer a question. The structures need not be identical trees.
  Use allocations to relate them. This breakdown is our design choice, not
  a prescription of ISO, SAF or the vehicle signal catalogue.
- **SAF domains × aspects** classifies viewpoints. A vehicle domain is a
  subsystem, not a row of that grid. Functional and logical questions can
  both be Conceptual. Functional behavior can describe the black box.
  Physical views can show either an external interface or internal structure.
  A file split does not determine the abstraction or the boundary.
- **Choose the viewpoint by the concern, not the decomposition level.**
  Start with the unfiltered whole-vehicle operating context at Level 1.
  Reuse it rather than copying the road environment. If a distinct local
  situation matters, identify its performers and relate it to the parent
  scenario or responsibility. A separate question may concern the selected
  system boundary and its external partners at any level. When both apply,
  relate the participants by shared parts or explicit bindings. See the
  [context choices](../../methodologies/sysmod-sysmlv2/saf-viewpoint-map.md#choosing-a-context-view).

### Platform execution-role ownership

**Update on 2026-12-12.** `VehiclePhysicalSystem` no longer composes
`SDVPlatformStack` or `VehicleTargetExecutionEnvironment` directly.
`DE4SDV_PlatformPhysicalSoftwareRealization::PlatformSoftwareRealization`
owns the central OS role and three `EmbeddedExecutionRuntime` roles.
`VehiclePhysicalSystem` composes `platformSoftware : PlatformSoftwareRealization`,
binds the network's `OSPlatformLayer` and `ExecutionRuntime` references to
those platform roles, and assigns each role to its existing E/E compute node
via `SoftwareToNodeAssignment`. Only `VehicleSensingAssembly` remains
a transitional mixed-layer asset on `VehiclePhysicalSystem`. The original
`SDVPlatformStack` and `VehicleTargetExecutionEnvironment` definitions stay
in place for their current product consumers until the unified PLEML cut.

**Update on 2026-12-13.** `VehiclePhysicalSystem` owns the actuation
application. The network references it and supplies commands and synchronized
time. The application checks commands, monitors their absence and supplies
set-points. Both use the same runtime on the actuation ECU. Neither owns that
runtime. The actuation zone gateway runs on a separate controller.

The platform supplies node clocks, a monotonic timer and device access.
Vehicle-level dependencies identify clients. `SoftwareToNodeAssignment`
places each capability. Neither relationship prescribes a driver API or a
custom hardware abstraction layer. Protocols and routing stay in the network.
The four nodes, competing traffic and idle CAN FD attachment describe the
reference topology, not a mandatory layout for all products.

### Middleware and clock roles

**Update on 2026-12-14.** The platform owns one central middleware role.
It connects to the central OS through `MiddlewareOSInterface`. The vehicle
places both on the same computer. It binds `eeSwCentralSCORE` to that role
for this gateway. Other products do not inherit an S-CORE selection.

The central computer may start after other nodes need time. The
[vehicle model](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml)
therefore separates two clock arrangements:

- **Vehicle candidate (`zonalTimeCandidate`):** the actuation zone starts
  first. It supplies gPTP to the central computer and the other zone.
  It supplies CanTSyn to the actuation ECU. The zone owns the bridge,
  not the central middleware. The [upstream time assumptions](../../textual-notation-of-model/packages/shared-assets/ee-vehicle-network/upstream.md#vehicle-time)
  inform this choice. They do not prove the startup order of our hardware.
- **Timing experiment:** the central computer supplies gPTP and the direct
  CAN time source. The actuation zone follows gPTP and supplies zone CAN
  time. The projector rejects other clock roles for these binaries.
  This is the only arrangement that the replay bench implements.

The network runs the protocols. The platform supplies the clock reading
and its quality at the same event. The gateway needs a qualified sample
to report delay. The supervisor needs one to check command age. The sample
must match the event and the expected time domain. Synchronization and
integrity must be valid. The monotonic expiry must be in the future.
The candidate uses the 5 ms limit from `REQ-EE-018` as an error budget
between issuer and receiver, not a separate allowance for each link.
The age window stays at −5 to +100 ms. A rejected command cannot reset
the monotonic absence timer. A clock correction cannot clear a stop.

`vehicleTimeDeploymentGap` remains open. Before deployment, bind the zonal
ports and clock provider on the target. Verify startup, loss and recovery,
the error budget and the watchdog independently of command timestamps.
The replay epoch provides none of that evidence.

### Central computer ownership

**Update on 2026-12-18.** The vehicle owns one `centralComputer` in its
[E/E assembly](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml).
It supplies both the network ports and the `hypervisorPort` that
`CentralComputeHardware` defines.
The platform stack references its host. It does not own another computer
or the vehicle's sensors.

The [S-CORE reference usage](../../model-based-product-line-engineering/product-models/middleware_autoware_score_configured_product.sysml)
binds `platformStack.hardware` to that computer. The standalone AEBS and
AAOS members do not inherit this binding. It identifies the host, not
the deployed software. The mapping from selected software to platform
roles remains open. No board or zonal runtime follows from this binding.

### Main software roles for the S-CORE reference

**Update on 2026-12-18.** The host binding alone does not identify which
software selections correspond to the roles that the vehicle network uses.
The [configured usage](../../model-based-product-line-engineering/product-models/middleware_autoware_score_configured_product.sysml)
now maps its main OS to `centralOS` and its main middleware to
`centralMiddleware`. The [generated stack](../../model-based-product-line-engineering/product-models/middleware_autoware_score_reference.sysml)
supplies the selections: Linux and Eclipse S-CORE.

These are typed connections, not bindings. A binding would give the same
part two different composite owners. The stack owns the selected layers.
The vehicle platform owns the roles. The vehicle already assigns both
roles to the central computer. No guest or zonal software follows from
these mappings. Other members still need their own mappings.

### Sensor ownership and perception software

**Update on 2026-12-19.** The vehicle no longer composes the mixed
`VehicleSensingAssembly` described below. The
[E/E assembly](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml)
owns the common motion sensors and the optional perception sensor group.
The IMU and wheel odometry remain mandatory. LiDAR, radar and camera are
independent options within the group. The SDV feature tree still requires
at least one category. The physical model alone does not enforce that rule.

The [ADAS/AD boundary](../../textual-notation-of-model/packages/shared-assets/adas-ad/vehicle_sensing_boundary.sysml)
defines both hardware groups and a separate software assembly. The vehicle
composes that software alongside E/E. The two connections describe access
to observations, not signal transport, a fusion algorithm or a host.
The standalone AEBS product reuses the definitions without importing the
vehicle. The simulated rig represents the hardware groups only.
`vehicleSensingIntegrationGap` tracks product bindings, signal semantics,
drivers and placement. No new runtime evidence follows from this split.

### Logical ownership of driving and ODD monitoring

**Update on 2026-12-24.** The [vehicle structure](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_logical_architecture.sysml)
places [ADAS/AD](../../textual-notation-of-model/packages/shared-assets/adas-ad/adas_logical_architecture.sysml)
beside the network and base services. Vehicle-target AEBS is common.
Closed-loop driving, driver assistance and ODD monitoring are optional
parts of ADAS/AD. Under `REQ-ODD-012`, the ODD monitor must not command,
gate or override the state of the independent emergency braking path.

The view shows ownership, not a valid combination of options. The
component views still show their own reference usages. The vehicle
reuses their definitions, not the usages or the results of past runs.
The method recognizes the component parts as logical allocation targets.
The enclosing `adas` part groups them. It is not the allocation target
for collision response. Review other responsibilities on their own merits.
`vehicleLogicalDomainsConsolidationGap` tracks the missing product
bindings, logical sensing interfaces and HMI integration.

### Vehicle operation in traffic

**Update on 2026-12-24.** The [vehicle context](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_operational_context.sysml)
shows the vehicle, driver, road and other traffic without a product filter.
The road can be empty. An approach to a slower vehicle does not by itself
require a warning or emergency braking.

The journey references five local stories: vehicle-target AEBS, closed-loop
driving, driver assistance, ODD monitoring and the driver-assistance display.
Each story retains its own subject, actors and operating conditions.
A change to a local story calls for a review of the journey.
The links do not prescribe a sequence or select a product.

### Vehicle response to a forward collision risk

**Update on 2026-12-25.** A middleware failure must not cause an uncontrolled
emergency intervention. The [vehicle functional boundary](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_functional_architecture.sysml)
performs two actions separately:

- `vehicleCollisionResponse` uses the existing vehicle-target AEBS flow.
  AEBS assesses risk, requests a warning under the warning conditions and
  evaluates driver override. Braking requires the activation conditions and
  no overriding condition that prevents intervention.
- `vehiclePathProtection` uses the platform function for `REQ-MW-006`.
  Its inputs concern middleware health and lifecycle status. Its output
  reports path protection status. The AEBS flow does not wait for that status.

Keep the vehicle allocations with the architecture that takes responsibility
for the work.
The functional package assigns `REQ-MW-006` to `vehiclePathProtection`.
The [vehicle logical architecture](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_logical_architecture.sysml)
imports the two actions and assigns them to parts of the same vehicle.
The functional package does not need to import the logical parts.

AEBS warning management handles the warning request.
Intervention decision and emergency coordination share
responsibility for the braking request. The base services health proxy
reports path status. It neither authorizes nor carries the braking request.

The journey link does not trigger a response. The model does not resolve
warning presentation, brake actuation or the override criteria. It does not
prove fault containment. `GAP-MW-029` remains open.

### Responsibility boundaries in the logical vehicle

**Update on 2026-12-25.** Apply [rule 12](../../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model)
at each responsibility boundary. Keep the levels and architecture layers
below. A part can group other parts for one responsibility and own another.
Decide from the required result, interfaces and decision authority.

For collision response, `vehicleCollisionAssignment` names AEBS as the
responsible subsystem. Its `groupedByAdas` reference keeps ADAS/AD on the
path without assigning it a decision. The [AEBS logical architecture](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_logical_architecture.sysml)
owns the ten subordinate assignments. `aebsAssignment` applies them to
the standalone system. The vehicle uses the same definition without
naming the internal components. For the separate path observation,
`groupedByServices` identifies base services as a grouping for the health proxy.
Neither assignment selects a configuration or closes an evidence gap.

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
     `#PhysicalSoftwareRealization` assets during `platform-software` and
     `adas-ad` consolidation; they must not be falsely nested inside an E/E
     wrapper while they still carry software concerns.
   - Logical elements in `VehicleLogicalSystem` map to physical discipline
     realizations in `VehiclePhysicalSystem` through SysML `allocate`
     relationships rather than mixed composition. Software placement onto
     vehicle compute nodes uses `SoftwareToNodeAssignment` from
     `#PhysicalSoftwareRealization` parts to `ComputeNode` usages inside
     `#PhysicalEERealization`.
   - `VehicleRequirements` targets the black-box `VehicleSystem` and holds
     whole-vehicle cross-domain requirements without prescribing a decomposition.
     `VehicleIntegrationRequirements :> VehicleRequirements` specializes
     `subject vehicle : VehicleLogicalSystem` to compose Level 2 subsystem
     requirement groups bound to the matching parts of that vehicle. Each
     domain keeps owning its own needs and requirements in its own folder.

2. **Adopt an orthogonal 2D Engineering Matrix (`Layers × Levels`, L1–L3/L4) with layer-by-file symmetry:**
   - **Vertical hierarchy (Levels):**
     - **Level 1 — Vehicle System:** black-box `VehicleSystem`, operational and
       conceptual contexts, `VehicleRequirements`, whole-vehicle functional
       architecture, Logical Reference Architecture root `VehicleLogicalSystem`
       (SAF Conceptual Domain), and SAF Physical Domain root
       `VehiclePhysicalSystem`.
     - **Level 2 — Vehicle Domains (Subsystems):** coarse, generation-stable
       functional domains:
       - **Active today:**
         - `ADAS/AD` (`packages/shared-assets/adas-ad/`): automated driving,
           active safety, sensing/perception, and operational design domain
           supervision.
         - `HMI / Cockpit` (`packages/shared-assets/hmi/`): occupant display and
           human-machine interaction.
         - `Vehicle Base Services` (technology-neutral logical communication,
           signal translation, time synchronization, diagnostics, and lifecycle
           coordination — logical vehicle-network transport and time-sync
           services live in `ee-vehicle-network/`, logical cross-cutting base
           services live in `platform-software/`, and both are realized in the
           SAF Physical Domain by `#PhysicalEERealization` network hardware and
           `#PhysicalSoftwareRealization` middleware/HAL stacks).
       - **Reference domains deferred until modeled:**
         - `Drive / Vehicle Motion` (propulsion, braking, steering motion control
           beyond the current E/E actuation boundary);
         - `Energy / Power` (high-voltage energy storage, charging, thermal);
         - `Body / Comfort` (doors, lighting, cabin climate, access);
         - `Connectivity / V2X` (off-board telematics, V2X, cloud pipelines).
     - **Level 3 — Logical Components / Function Groups:** white-box
       decomposition inside each Level 2 domain. Under `ADAS/AD`, Level 3
       components include **Vehicle Sensing**, **Driving Functions** (AEBS,
       Closed-Loop Driving, Driver Assistance), and **ODD Monitoring**.
     - **Level 4 — Leaf Logical Elements (optional, inside Level 3):**
       fine-grained logical responsibilities that allocate directly to Physical
       E/E or Software realization elements. No deeper logical tier is added.
   - **Horizontal abstraction layers (repeated consistently per active level):**
     - **Black-box boundary:** `<SoI>System` definition, operational or
       conceptual `SystemContext`, and `<Domain>Requirements` targeting
       `<SoI>System`.
     - **Context scope rule:** Level 1 operational context (SAF Operational
       Domain, `OperationalContextDefinitionViewpoint`) acts as an unfiltered
       whole-vehicle superset by default. Level 1 and Level 2 conceptual
       `SystemContext` (SAF Conceptual Domain,
       `SystemContextDefinitionViewpoint`) narrow the system-of-interest
       boundary and external actors when modeled.
     - **White-box architecture:** Functional (`F`, specializing `<SoI>System`
       via `<SoI>FunctionalBoundary`), Logical (`L`, `#LogicalArchitecture`
       roots or structural logical integration roots), and Physical (`P`,
       `#PhysicalEERealization` and `#PhysicalSoftwareRealization` roots or
       structural physical integration roots).
   - **Layer-by-file symmetry in `packages/shared-assets/vehicle/`:** Level 1
     follows the same concern-per-file layout as Level 2 domains:
     `vehicle_system.sysml`, `vehicle_operational_context.sysml`,
     `vehicle_requirements.sysml`, `vehicle_functional_architecture.sysml`,
     `vehicle_logical_architecture.sysml`, and
     `vehicle_physical_architecture.sysml`. Each file is created lazily per
     [ADR 0021](0021-make-model-elements-earn-their-place.md) only when real
     content earns it.
   - **Structural integration-root detection (zero new kernel anchors):**
     `de4sdv-method-kernel` remains slim and domain-agnostic without new
     integration-root metadata anchors. Method evaluators detect logical and
     physical integration roots structurally from their composed
     `#LogicalArchitecture` and `#Physical*Realization` parts.

3. **Adopt Central/Zonal Physical Architecture:**
   - `VehiclePhysicalSystem` composes one Level 1 `#PhysicalEERealization` root
     (`VehicleEERealization`, owned in
     `packages/shared-assets/vehicle/vehicle_physical_architecture.sysml`)
     alongside peer `#PhysicalSoftwareRealization` suites (`platform-software`,
     `adas-ad`, `hmi`, `ee-vehicle-network`).
   - `VehicleEERealization` declares shared vehicle-level `ComputeNode` usages
     once (such as the `centralComputer` variation) and composes Level 2
     `#PhysicalEERealization` sub-assemblies top-down — `ee-vehicle-network/`'s
     zonal network and controller topology alongside `adas-ad/`'s `[0..1]`
     physical sensor sub-assembly
     (`perceptionSensors : PerceptionSensorsEERealization`) — so Level 2
     domains never cross-import each other.
   - Cross-domain `SoftwareToNodeAssignment` allocations are authored at
     **package level** (never inside `part def VehiclePhysicalSystem`),
     assigning `#PhysicalSoftwareRealization` parts to E/E `ComputeNode`s.

4. **Adopt connected multi-tree PLEML `1.1.1` variability and package-level `require` composition:**
   - Connected System 1 PLEML `1.1.1` feature models separate problem-space
     vehicle capabilities from solution-space sensing and platform/compute
     trees.
   - Compute variability separates `centralCompute` (HPC compute and Linux/AAOS
     host stack) from `zonalCompute` (MCU/NXP/Zephyr zonal stack) so HPC and
     zonal platforms co-exist in one product configuration without creating dead
     features.
   - Cross-tree compatibility uses `requiresFeatures`, `xorFeatures`,
     `impliesFeatures`, and non-authoritative proxy features (`#feature` usages
     redefining `externalRepresentation` so `isAuthoritative` is false).
     Shared-asset variability keeps
     [ADR 0027](0027-bind-varying-elements-in-the-feature-models.md) one-way
     `#FeatureBinding` dependencies owned in `feature-models/`.
   - `<Domain>Requirements` specifications compose concrete package-level
     `requirement <'REQ-...'>` usages through cross-package `require`
     composition (`require reqFoo;`). Package-level requirements keep direct
     `verify reqFoo;` links without `FeatureChaining` churn, while `@PLEML::FCFGB`
     product models emit nested `:>>` multiplicity overrides (`requirement :>> domainReqs { requirement :>> reqOpt[0/1]; }`).

5. **Keep repository folders aligned with engineering ownership without empty stubs (ADR 0021):**
   - `packages/shared-assets/` contains folders only for active domains with
     real modeled assets, resolving the earlier `ee-vehicle-network/` vs
     `platform-stack/` overlap cleanly:
     - `vehicle/` — Level 1 `VehicleSystem`, `VehicleLogicalSystem`, SAF
       Physical Domain root `VehiclePhysicalSystem`, top-level
       `#PhysicalEERealization` root `VehicleEERealization` (declaring shared
       vehicle-level `ComputeNode`s and composing Level 2 E/E sub-assemblies
       top-down), `VehicleRequirements`, and lazy operational/functional files.
     - `ee-vehicle-network/` — technology-neutral logical vehicle-network
       transport/time-sync services (`#LogicalArchitecture`), zonal E/E network
       topology and zonal controller/actuation `ComputeNode` sub-assemblies
       (`#PhysicalEERealization`), and embedded HAL/gateway software
       (`#PhysicalSoftwareRealization`).
     - `platform-software/` — shared vehicle software platform realizations in
       the SAF Physical Domain (`#PhysicalSoftwareRealization`: operating
       systems, hypervisors, middleware stacks, execution runtimes, and derived
       application-middleware adapters) plus logical cross-cutting base
       services, replacing the transitional `platform-stack/` overlap once
       `SDVPlatformStack` and `VehicleTargetExecutionEnvironment` split cleanly
       into pure E/E compute hardware vs platform software.
     - `adas-ad/` — Level 2 ADAS/AD logical domain (including Level 3 sensing,
       driving/AEBS, and ODD monitoring), its discipline realizations, and
       transitional `VehicleSensingAssembly` until split into pure E/E sensor
       sub-assemblies vs perception software.
     - `hmi/` — Level 2 HMI/Cockpit logical domain and its realizations.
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
- Establishes an orthogonal `Layers × Levels` matrix where every active level
  uses the same black-box `<SoI>System` and white-box `F`/`L`/`P` structure.
- Keeps `de4sdv-method-kernel` slim and domain-agnostic through structural
  integration-root detection rather than domain-specific kernel anchors.
- Resolves hardware-vs-software ownership cleanly across `vehicle/` (Level 1
  `VehicleEERealization` and shared central compute), `ee-vehicle-network/`
  (zonal E/E network topology and logical transport), and `platform-software/`
  (OS, hypervisor, middleware, runtime, and adapters), with strictly top-down
  Level 1 to Level 2 imports.
- Prevents dead-feature conflicts between HPC (`centralCompute`) and zonal MCU
  (`zonalCompute`) configurations while preserving direct `verify` traceability
  through package-level `require` composition.
- Groups `sensing`, `driving`/AEBS, and `odd` at their true Level 3 granularity
  under one Level 2 `ADAS/AD` subsystem instead of flattening them into peer
  vehicle domains.
- Aligns DE4SDV's logical domain boundaries with COVESA VSS branches and
  automotive reference architectures while keeping repository folders free of
  speculative empty stubs.

### Negative and tradeoffs

- Contributors must keep logical service declarations (e.g., `SignalTranslator`,
  `CommandCarrier`, `ClockSynchronizer`) distinct from their physical E/E and
  middleware realizations (`Ethernet`, `CAN FD`, `AAOS SDV`, `Eclipse S-CORE`)
  and link them with `allocate`.
- Cross-domain `SoftwareToNodeAssignment` allocations must live at package
  level alongside `VehiclePhysicalSystem`, not nested inside its `part def`
  body.
- Existing `packages/architecture/sdv_platform_stack.sysml` and
  `execution_environments.sysml` remain in place until the unified PLEML receipt
  cut moves software layers into `packages/shared-assets/platform-software/`
  and hardware compute nodes into E/E realization.

## Alternatives not chosen

- **Per-domain duplicate compute nodes instead of one Level 1 `VehicleEERealization`:**
  Declaring shared vehicle computers independently inside `adas-ad/`, `hmi/`,
  and `ee-vehicle-network/` splits hardware ownership, violates single-home
  compute-node rules, and forces Level 2 domains to cross-import each other to
  reference shared ECUs.
- **Domain-specific integration-root anchors in `de4sdv-method-kernel`:**
  Adding vehicle-specific anchor metadata ties the reusable method kernel to
  automotive vocabulary ahead of its domain-agnostic Sysand release.
- **One exclusive compute-node feature group for HPC and zonal MCUs:** Combining
  central HPC (Linux/AAOS) and zonal MCU (NXP/Zephyr) choices in one exclusive
  group blocks valid central/zonal vehicles that combine both tiers and creates
  dead features.
- **Duplicating requirement definitions inside `<Domain>Requirements` containers:**
  Copying requirements inside container definitions breaks direct `verify`
  links or forces fragile `FeatureChaining` rewrites across verification
  packages.

## Non-decisions

- Does not invent requirements, interfaces, or empty SysML packages for deferred
  domains (`Drive / Vehicle Motion`, `Energy / Power`, `Body / Comfort`,
  `Connectivity / V2X`).
- Does not add new integration-root metadata anchors to `de4sdv-method-kernel`.
- Does not change PLEML feature-model syntax, ADR 0027 binding placement, or
  System 1 / System 2 isolation rules.

## Links

- [ADR 0003: Package COVESA VSS as a draft SysML v2 library](0003-package-covesa-vss-as-sysmlv2-library.md)
- [ADR 0004: Adopt ASELCM three-system framing for DE4SDV](0004-adopt-aselcm-three-system-framing.md)
- [ADR 0021: Model elements earn their place](0021-make-model-elements-earn-their-place.md)
- [ADR 0028: Slim the method kernel to normative structural discovery](0028-slim-method-kernel-to-normative-structural-discovery.md)
- [ADR 0029: Adopt living 150% shared assets and full PLEML-based MBPLE](0029-adopt-living-shared-assets-and-full-pleml-mbple.md)
- [MBPLE & shared-assets consolidation plan](../plans/2026-12-07-mbple-pleml-shared-assets-cleanup.md)

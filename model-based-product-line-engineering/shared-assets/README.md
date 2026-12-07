# Shared Assets

This directory is a transitional pointer, not a storage location. Current
SysML v2 shared-asset supersets live under
`textual-notation-of-model/packages/architecture/`. Under
[ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md),
living shared assets consolidate into
`textual-notation-of-model/packages/shared-assets/`. This pointer directory
retires once migration finishes.

| Shared asset | Configurable owners |
|---|---|
| `sdv_platform_stack.sysml` | `SDVPlatformStack` |
| `execution_environments.sysml` | `EngineeringExecutionEnvironment`, `VehicleTargetExecutionEnvironment` |

The PLEML feature bindings and the DE4SDV derivation rules resolve native
`variation`/`variant` declarations in these owners (ADR 0022). Until step S7
the mappings of the YAML Feature Catalogues were their non-authoritative
shadow. Engineering and vehicle-target execution environments remain
separate configurable families even though they reuse common execution-node,
operating-system, runtime, and evidence vocabulary.

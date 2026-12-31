# Product Models

This directory contains generated SysML v2 projections and three hand-authored
composites. Do not edit the projections directly. The configurator generates
them from committed PLEML receipts under
[ADR 0022](../../docs/architecture-decisions/0022-adopt-pleml-as-product-line-authority.md).
Review the composites through the normal pull request and privileged validation path.

| File | Source configuration (receipt) | Scope |
|---|---|---|
| `aebs_autoware_linux_lidar_camera.sysml` | `aebsAutowareLinuxLidarCamera` (`sdv_product_line.receipt.json`) | Standalone AEBS reference member platform projection |
| `middleware_autoware_aaos_sdv_reference.sysml` | `middlewareAutowareAAOSSDVReference` (`sdv_product_line.receipt.json`) | AAOS-integrated middleware reference member platform projection |
| `closed_loop_driving_autoe2e_score_reference.sysml` | `closedLoopDrivingAutoE2ESCOREReference` (`sdv_product_line.receipt.json`) | Closed-loop driving reference configuration of INC-DRIVING-001. AutoE2E on S-CORE on Linux on the main side, the KVM host, with an AAOS SDV guest. Valid, not admitted. |
| `driver_assistance_visionpilot_score_reference.sysml` | `driverAssistanceVisionPilotSCOREReference` (`sdv_product_line.receipt.json`) | Driver-assistance reference configuration of INC-DRIVING-002. VisionPilot on S-CORE on Linux on the main side, the KVM host, with an AAOS SDV guest. Valid, not admitted. |
| `middleware_autoware_score_reference.sysml` | `middlewareAutowareSCOREReference` (`sdv_product_line.receipt.json`) | S-CORE-integrated AEBS reference member platform projection (INC-MW-011) |
| `apollo_qnx_qvm.sysml` | `apolloQNXQVMVariant` (`sdv_product_line.receipt.json`) | SDV platform projection |
| `inc_aebs_009a_jetson_execution_environment.sysml` | `incAEBS009AJetsonExecutionEnvironment` (`engineering_execution_environments.receipt.json`) | Inspected exact maintained System 2 environment projection; historical run has coarser identity |
| `apple_silicon_macos_candidate.sysml` | `appleSiliconMacOSCandidate` (`engineering_execution_environments.receipt.json`) | Planned System 2 candidate projection |
| `nxp_zephyr_vehicle_target_candidate.sysml` | `nxpZephyrVehicleTargetCandidate` (`vehicle_execution_environments.receipt.json`) | Planned System 1 candidate projection |
| `aebs_autoware_reference_product.sysml` | hand-authored composite | Composite AEBS reference member. Specializes the governed `StandaloneAutowareAEBSReferenceMember` decision and types its `platformStack` by the generated `AEBSAutowareLinuxLidarCamera` projection. Records model-native reference dependencies from its `aebsLogicalSystem`/`aebsSoftware` instances to the canonical `DE4SDV_AEBSLogicalArchitecture::system` and `DE4SDV_AEBSPhysicalSoftwareRealization::physicalSoftware` usages. These are reference traces only — no executable semantic query maps them yet. The canonical binding itself does not resolve platform-stack variants (the projection does) or sensing selections (the feature configuration). It also does not make the composite a resolved configured product. |
| `middleware_autoware_aaos_sdv_configured_member.sysml` | hand-authored composite | `MW-CONFIG-001` binds the AAOS integration layer to the selected stack. |
| `middleware_autoware_score_configured_product.sysml` | hand-authored composite | `MW-CONFIG-002` binds the S-CORE integration layer to the selected stack and its hardware reference to the vehicle's central computer. |

Each generated file records the digests of its receipt, of the receipt's
elements, of its configuration, of its feature model and of its shared asset.
The default and `--format pleml` produce the same unified model. Use
`--format legacy` only to request a flat projection for a model with
only flat part choices.

```bash
python tools/configure_variant.py \
  --receipt model-based-product-line-engineering/feature-models/receipts/<feature model>.receipt.json \
  --configuration <configuration> --format pleml \
  --output model-based-product-line-engineering/product-models/<file>.sysml
```

The configurator replays the receipt first and refuses one that does not
hold. Variation and variant identity come from the receipt, and each
selection outside the projection is labelled by its PLEML feature path. Until
step S7 of ADR 0022, the YAML path of the configurator was a non-authoritative
shadow. Until then, the parity check required its projection of each committed
file to have the same normalised body.

## Derived product models and configured products

A product model has two stages in DE4SDV.

A **derived product model** (a projection) is generated. The configurator
writes it from a feature configuration and the receipt of that
configuration. It specializes the shared asset of its feature model, for
example `SDVPlatformStack`. The generated package imports `PLEML::FCFGB`.
The `@FCFGB` metadata on the package names the configuration and feature
model. Each variant
selection redefines a usage of the shared asset (`part :>> x = x::variant;`).
A consumer imports the definition from its product package, for example
`private import DE4SDV_AEBSAutowareLinuxLidarCameraProductModel::AEBSAutowareLinuxLidarCamera;`.
The generated files in this directory are derived product models. Do not edit them by
hand. Generation goes in one direction only: an edit here does not reach
the feature configuration or the shared asset. To change a derived product
model, change its feature configuration or the shared asset, and generate
it again.

A **configured product** completes one derived product model for one
product. The middleware composites live here. Other configured products
can reside in their domain models.
A configured product adds engineering content that the product line does not manage as
variants. An example is a middleware integration layer with its processes
and connections. That content refers to the platform-stack parts that it
uses. A binding makes each reference the same thing as its part, so each
part has one owner. A configured product carries a configuration identity,
for example `MW-CONFIG-001` or `MW-CONFIG-002`, and verification evidence
binds that identity. `MW-CONFIG-002` also records the SHA-256 of its
receipt. A **configured member** is the configured product of an admitted
member. The examples are the configured members
[`MW-CONFIG-001`](middleware_autoware_aaos_sdv_configured_member.sysml)
of INC-MW-009 and
[`MW-CONFIG-002`](middleware_autoware_score_configured_product.sysml)
of INC-MW-011, a member since the scope revision of ADR 0023.

Only the `MW-CONFIG-002` usage binds the stack's hardware reference to
`vehiclePhysicalSystem.vehicleEERealization.centralComputer`. The vehicle
owns that computer. The generated stack does not select a network topology,
a board or a zonal runtime. See [central computer ownership](../../docs/architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md#central-computer-ownership).

To trace the main software in `MW-CONFIG-002`, start with the
[generated stack](middleware_autoware_score_reference.sysml). Follow the
two connections on the [configured usage](middleware_autoware_score_configured_product.sysml)
to the roles in `vehiclePhysicalSystem.platformSoftware`.

| Selected layer | Connection | Platform role |
| --- | --- | --- |
| `osPlatform` (Linux) | `mapMainOS` | `centralOS` |
| `middleware` (Eclipse S-CORE) | `mapMainMiddleware` | `centralMiddleware` |

The [vehicle](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml)
assigns both roles to the same central computer. The connections do not
select variants, place the Android guest or prove deployment.
They cover only these two roles for this member. The shared
[platform consolidation gap](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_system.sysml#L48)
remains open for the rest of the product line.

Five configured products bind the SDV receipt digest as `receiptSha256`.
`MW-CONFIG-002`, `DRIVING-CONFIG-001` and `DRIVING-CONFIG-002` use the
Autoware S-CORE, AutoE2E and VisionPilot records, respectively.
`HMI-CONFIG-001` and `ODD-CONFIG-001` share the VisionPilot record with
`DRIVING-CONFIG-002`.

When you replace the receipt, keep these identities and update all five
bindings. Keep the original digests in historical run records. In the pull
request, state whether each configuration's own receipt record changed.
By the decision of 2026-11-17, a record has not changed when both conditions hold:

- its only difference is added states omitted for features that it does not
  select; and
- every other entry is the same.

Compare validity, reasons, derived variants and their IDs, admission,
selected features, projection name, source, description and element ID.
Also compare active and inactive elements, active requirements and active
verification cases. An omitted mandatory feature counts as selected
([configuration evaluation](../../docs/product-line-engineering/pleml-configuration-evaluation.md#what-it-decides)),
so a new mandatory feature changes the record.

The shared assets hold common content and the choices that vary across
products. Under
[ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md),
the configured-product wrappers in `packages/features/` remain until the
product models preserve their configured subjects and verification paths.
Generating a package does not retire a wrapper or admit a configuration.

## Validation boundary

The configurator writes what the receipt records: the DE4SDV evaluation of
the serialized configuration. It decides nothing itself, and it does not
prove subtype conformance or full semantic validity. Treat a projection as
draft until the privileged SysML validation workflow passes on the reviewed
commit.

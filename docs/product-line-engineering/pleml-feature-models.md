# PLEML feature models and configurations

**Status:** the product-line authority of
[ADR 0022](../architecture-decisions/0022-adopt-pleml-as-product-line-authority.md)
since its switch (step S6). Nothing here is qualification, adoption evidence
or a compliance claim; every record says `qualified: false`.
**Decision authority:** Orkun Yilmaz, DE4SDV technical lead and maintainer.

These models restate the YAML catalogues and every Bill-of-Features with the
exact-pinned PLEML library. PLEML is the configuration-validity authority of
the feature models, the configurations and their bindings, and DE4SDV
evaluates the configurations and derives their variants. The YAML catalogues,
the Bills-of-Features and the YAML path of `tools/configure_variant.py` were a
non-authoritative shadow from the switch until they retired at step S7. The
rollback tag `pleml-yaml-authority-final` keeps them as they were before the
switch, and the Git history keeps the versions that S7 deleted.

## What the models contain

| Family | Feature model | Configurations |
|---|---|---|
| SDV product line | [`sdv_product_line.sysml`](../../model-based-product-line-engineering/feature-models/sdv_product_line.sysml) (composing [`platform_stack.sysml`](../../model-based-product-line-engineering/feature-models/platform_stack.sysml), [`vehicle_sensing.sysml`](../../model-based-product-line-engineering/feature-models/vehicle_sensing.sysml), and [`vehicle_capabilities.sysml`](../../model-based-product-line-engineering/feature-models/vehicle_capabilities.sysml)) | the six SDV configurations, plus the invalid fixture and the 17 parity probes under `fixtures/` |
| Engineering execution environments (System 2) | [`engineering_execution_environments.sysml`](../../model-based-product-line-engineering/feature-models/engineering_execution_environments.sysml) | `inc_aebs_009a_jetson.sysml`, `apple_silicon_macos_candidate.sysml` |
| Vehicle-target execution environments (System 1) | [`vehicle_execution_environments.sysml`](../../model-based-product-line-engineering/feature-models/vehicle_execution_environments.sysml) | `nxp_zephyr_vehicle_target_candidate.sysml` |

Under [ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md), `SDVProductLineFeatureTree` composes three connected System 1 sub-trees.
`PlatformStackFeatureTree` holds technical platform choices and links `autoE2E` and `visionPilot` to `VehicleSensingFeatureTree::camera` via cross-tree constraints `C012` and `C014`.
`VehicleCapabilitiesFeatureTree` separates stakeholder capability options.
Common-core domains without product variability carry no empty feature tree, and System 2 stays isolated.

Each feature model is a `#featureModel` definition whose feature tree is a
`#featureTree` definition. Each configuration is a `#featureConfiguration`
typed by that tree. It lives in its own file so the fixture can stay outside
the authority roots. The filename uses the stem of its retired
Bill-of-Features in snake case. The parity probes never had a
Bill-of-Features (see [The parity probes](#the-parity-probes)).

How the catalogue was restated:

- **IDs.** Every `F-` and `PL-` ID is the SysML short name of its feature or
  tree, and every constraint ID that of its constraint.
- **Common content.** A `C-` common-capability node has no feature and no
  element: features distinguish member products. Pedestrian and bicycle
  detection therefore sit directly under the capabilities feature.
- **Structure.** A mandatory grouping node becomes a `[1]` feature that holds
  its variation points. An alternative group becomes a `[1]` feature whose
  `[0..1]` choices subset it. The perception sensors become a `[1..*]` group,
  and an optional capability becomes a `[0..1]` feature. Every feature keeps
  the Development binding time; the four capabilities with an unassigned
  binding time carry `#UnassignedBindingTime`. The HMI display binds during
  Development, as common content of every member (ADR 0026, decision 4).
- **Exclusions.** C001 and C003 (allowed lists) and C004 and C005 become
  exclusions. C002 and C006 never fire in any structurally valid selection,
  so they are dropped as constraints; their rationale stays in the model.
  The execution-environment constraints become requires constraints.
- **The two sides of one SoC** (INC-MW-011 phase 9, owner decisions of
  2026-10-21 and 2026-10-22). The platform has a main side and an optional
  guest side under the hypervisor. The main side is the execution domain that
  runs the vehicle application (`operatingSystem`). The guest side holds the
  groups `guestOperatingSystem` {`guestAndroid`, `noGuestOperatingSystem`} and
  `guestMiddleware` {`guestAndroidSDV`, `noGuestMiddleware`}. In the SDV
  feature model, each none choice is named `no<Group>` after its group:
  `noMiddleware`, `noHypervisor`, `noGuestOperatingSystem` and
  `noGuestMiddleware`. That convention comes from the owner decision of
  2026-10-25; before it, the guest choice was `noGuestOS`. The vehicle-target
  feature model names its none choices `noConcrete<Group>`, like its superset
  variants. With KVM the main side is the KVM host. The `middleware` group is
  the middleware that the vehicle application integrates with, so its
  derivation rules stay. The capability `hmiDisplay` does not select a guest.
  Four requires constraints relate the sides: C007 `noHypervisor`
  requires `noGuestOperatingSystem`, C008 `guestAndroidSDV` requires
  `guestAndroid`, C009 `androidSDV` requires `guestAndroidSDV` and C011
  `autoware` requires `linux`. C010, `hmiDisplay` requires `guestAndroidSDV`,
  went with ADR 0026 (decision 3).
- **Bindings.** Each directly selectable variant has one feature binding.
  The variant is the client. Its binding takes the name
  `<variation><Variant>Binding`. The superset keeps `OS` in its names
  (`osPlatform`, `guestOSPlatform`, `guestOSHypervisorBoundary`), so the
  binding of `noGuestOperatingSystem` is `guestOSPlatformNoneBinding`. The
  feature names spell the term out (`operatingSystem`,
  `guestOperatingSystem`), and the feature IDs keep `OS`
  (`F-PLATFORM-GUEST-OS-NONE`).
- **Derivation.** The application-middleware adapter is a derived variation,
  `D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER`, with the eight rules of the
  catalogue as derivation rules. INC-DRIVING-001 and INC-DRIVING-002 each
  added the rule of their application with Eclipse S-CORE. A derived variant
  is never a feature, and no `#FeatureBinding` or configuration entry targets
  one. Under
  [ADR 0027](../architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md),
  a shared element can depend on one feature or one derived variant.
  `#DerivedVariantBinding` points from the element to the derived variant.
- **Correspondences.** Each SDV feature that restates a governed-scope element
  has a dependency to it; the governed scope classifies it. A derived
  realization of an admitted alternative corresponds to that alternative.
  Each execution-environment family corresponds as a whole: the engineering
  family to the excluded System 2 concern, the vehicle-target family to the
  deferred vehicle runtime variability.
- **Projection metadata.** Each feature model carries its catalogue's
  projection block, and each configuration carries the name of its projection.
  The metadata sits in the body of the element it annotates, never in an
  `about` from outside. The evaluator reads only the metadata an element owns.
- **Descriptions.** The doc of a configuration is its Bill-of-Features'
  description, a `false` selection is a `[0]` redefinition, and an unlisted
  feature is left unset. Every feature owns a doc, its description: one or
  two plain sentences on what the feature means. The doc restates no scope
  classification, which the governed scope owns, and no rule, which its
  constraint owns. A test requires the doc on every feature
  (`tests/test_feature_model_docs.py`), and the viewer's Feature Configurator
  shows it.

## Which driving system applies

AutoE2E and VisionPilot can both use Eclipse S-CORE. The middleware alone
does not select either driving system. `autoE2E` selects the subject
`candidateDrivingSystem`. REQ-DRIVING-014 also needs `eclipseSCORE` for
the transport of plans and commands. The software realization follows
the adapter that the two selections derive, `autoE2EToSCORE`.

REQ-DRIVING-018 and REQ-DRIVING-019 test whether the receiver can affect
planning or control. They apply even when no receiver takes the data.
Their comparison runs use AAOS SDV. They do not select a cockpit display.

## When the guest middleware matters

An Android guest can run without AAOS SDV middleware. Two configurations
can therefore select the same VisionPilot to S-CORE adapter but have
different requirements. The decision of 2026-12-19 keeps both conditions
in each of two derived endpoints. Neither is a feature to select.

| Endpoint | Required selections | What follows the endpoint |
| --- | --- | --- |
| `cockpitDisplayEndpoint::visionPilotAAOS` | `visionPilot` and `guestAndroidSDV` | This display and its ten requirements |
| `guestDeliveryEndpoint::scoreToAAOS` | `eclipseSCORE` and `guestAndroidSDV` | REQ-DRIVING-042, REQ-DRIVING-043 and REQ-ODD-009 |

Each endpoint refers to the existing guest middleware. Every other pair
for that endpoint derives `none`. The rules cover all ten application and
guest pairs and all eight middleware and guest pairs. They do not make
an invalid selection valid. The driver-assistance and monitor subjects
still require VisionPilot. An S-CORE member with another application does
not inherit their requirements. REQ-DRIVING-040 adds only the guest
middleware through a direct binding. General HMI content and admission
stay unchanged.

## The closed world

The ten adapter rules and the exclusions of Openpilot, Apollo, AutoE2E and
VisionPilot cover all twenty application-middleware pairs, each exactly once.
Each allowed pair has a derivation rule, and each unsupported pair has an
exclusion. Each adapter rule has one application and one middleware premise.
Each valid configuration must match exactly one rule for the adapter and
one for each guest endpoint.

The allowed lists of C001 and C003 stay the reviewed source in the rationale
of their exclusions, and C002's list stays in its rationale comment. The
complement check proves that each exclusion set equals the complement of its
list over the current main-side operating-system options. A new option
therefore fails CI until the rules are re-assessed. C002's list names every
main-side option: the AAOS SDV partner runs in the guest (C009). The requires
constraints C007 to C011 state their rules exactly, so they need no allowed
list. A later guest operating system, for example, falls under C007 with no
edit.

A test also evaluates the closed world for every structurally valid selection
of each feature model. It pins the verdicts given by the model's groups,
exclusions, requires constraints, and derivation rules: validity, the
constraint IDs, and the derived adapter. Structurally invalid selections are
outside the enumeration, because an exclusion presumes the exactly-one
structure of its group.

The pinned counts are a reviewed table. Until S7 the test required the
verdicts to equal the configurator's on the YAML catalogue, selection by
selection. The two-sided platform of INC-MW-011 phase 9 changed the SDV
table. Since then, the test computes the table with its lexical model of the
model text only. In the phase-9 review on 2026-10-22, a one-off run of the
DE4SDV evaluator checked a hand-built synthetic mirror of the tree (revision
1fb1250f). That run agreed with the table selection by selection. It is not in
the repository, and CI does not repeat it.

| Feature model | Structurally valid selections | Valid | Verdict classes |
|---|---|---|---|
| SDV product line | 215,040 | 26,976 | 162 |
| Engineering execution environments | 27 | 3 | 10 |
| Vehicle-target execution environments | 8 | 2 | 7 |

The 26,976 valid SDV selections break down into two groups:

- Autoware, Openpilot, and Apollo have 218 valid platform and display
  selections in total. Each pairs with the 112 choices of the sensors and the
  four other capabilities, which no constraint names.
- AutoE2E and VisionPilot each have 20 valid platform and display selections
  (Linux; Eclipse S-CORE, the one pair with a rule). Each pairs with the four
  sensor choices that keep the camera and the 16 choices of the four other
  capabilities.

Each valid selection derives exactly one adapter, and all ten adapter rules
stay reachable.

## Admission

The governed scope is the admission authority, so a configuration can be
valid without being admitted. Admission requires validity: an invalid
configuration is never admitted, however its features correspond. The
correspondences are read as the PLE-S record read its catalogue
correspondence, the reading that reproduced its retained verdicts. A valid
configuration is admitted when all of these hold:

- Every selected choice and leaf corresponds to an admitted alternative or to
  common content. One that corresponds only to reference-only, deferred or
  excluded content, or to nothing, blocks.
- A grouping feature carries no admission. A group feature's correspondence
  (`vehicleApplication`, `perceptionSensors`) classifies its variation point:
  it is a note and never blocks. An execution-environment family corresponds
  as a whole, so its classification applies to every configuration of the
  family.
- The selections realize exactly one admitted alternative and select every
  derived realization of it. A shared realization is read by intersection
  ([ADR 0023](../architecture-decisions/0023-admit-score-integrated-aebs-reference-member.md),
  decision 4). Each selected choice or leaf with an alternative correspondence
  names a set of alternatives. A family that corresponds to an alternative as a
  whole also names a set. The configuration realizes the one alternative that
  all these sets share. When there is no such set, or the sets share no
  alternative or more than one, it is not admitted. A choice or leaf with no
  alternative correspondence does not narrow the intersection. While every
  choice corresponds to one alternative, this gives the same verdicts as the
  union of the alternatives.
- Every common asset that features represent is represented by all of them.
  A choice is exempt only where the realized alternative selects another
  member of its group. Since INC-MW-011 phase 9, no member needs that
  exemption. All three run Autoware on Linux on the main side, and the guest
  choices correspond to both integrated alternatives (ADR 0023). Every member
  selects the HMI display, common content of every member (ADR 0026). Common
  content without a feature is part of every member.

The three governed members of ADR 0014 and ADR 0023 are therefore admitted:

- the standalone member (`aebs_autoware_linux_lidar_camera`);
- the AAOS-integrated member (`middleware_autoware_aaos_sdv_reference`);
- the S-CORE-integrated member (`middleware_autoware_score_reference`).

The other SDV configurations are not admitted. They are Apollo on QNX,
`closed_loop_driving_autoe2e_score_reference` (INC-DRIVING-001), and
`driver_assistance_visionpilot_score_reference` (INC-DRIVING-002). The two
driving configurations fail admission because their applications correspond to
the deferred driving-stack variability. No configuration of either
execution-environment family is admitted. The engineering family is the
excluded System 2 concern, and the vehicle-target family is the deferred
vehicle runtime variability. A test computes these verdicts from the model. The
evaluator of step S2 owns the verdict.

## Features that distinguish no member yet

Ontology rule R001 asks every feature to distinguish at least one member
product from another. These features restate catalogue options that no
configuration of their family selects, or that every one selects:

| Family | In every configuration | In no configuration | In no governed member yet, with no governed-scope element |
|---|---|---|---|
| SDV product line (6 configurations) | none | Openpilot, AUTOSAR Adaptive, main-side Android, ACRN, and pedestrian and bicycle detection | adaptive cruise control and lane-keep assist |
| Engineering execution environments (2) | none | the Intel x86-64 nested-KVM host, the x86-64 Linux AOSP build, and nested-KVM Cuttlefish | none |
| Vehicle-target execution environments (1) | NXP compute, Zephyr and native Zephyr | the three "no concrete" choices | none |

The HMI display (INC-MW-011 phase 9) left the table with the scope revision
of ADR 0023 and ADR 0026. It corresponds to common content, and a non-member
configuration can leave it out, as with `autoware` and `linux`. Specifically,
of the six SDV configurations, five select the HMI display: the three members,
the AutoE2E configuration, and the VisionPilot configuration. The Apollo on QNX
configuration leaves it out. The VisionPilot display does not resolve the
common selection. For example, the standalone member still needs a Linux
display even though it has no AAOS SDV guest.

They stay features. The migration restates the full catalogue, reference-only
options included (owner decision O1 of the plan), and a family with one
configuration can distinguish nothing. The ontology classification of ADR 0022
decision 8 keeps R001 on the ontology `Feature`, the kernel
`ProductLineFeatureCandidate`. A feature of a PLEML feature model is a distinct
element: a configurable option of the catalogue. The grouping and group
features are structure, not member distinctions.

## The production surface

Since the switch, the feature models and member configurations are model roots.
They serve as reviewed export roots of the API baseline, validation roots,
viewer roots, and roots of the served model's drift gate. Both the method check
and the licensed validation run on them. The PLEML library is a pinned
dependency of the API baseline ([provisioning](pleml-provisioning.md)).

No production selector reads `feature-configurations/fixtures/`.
The PLE authority job validates and serializes the feature models, their
configurations and the fixtures. These inputs import the PLEML library.
The nine generated product models import only `PLEML::FCFGB` from that
library. They use this metadata to identify the source configuration and
feature model. They do not define the selections.

## Central and zonal compute probe

Can one vehicle select Linux and Zephyr without putting both in the same
exclusive group? The [probe model](../../model-based-product-line-engineering/feature-configurations/fixtures/vehicle_compute_probe_model.sysml)
uses separate groups, as [ADR 0030](../architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md) requires.
The [test configuration](../../model-based-product-line-engineering/feature-configurations/fixtures/central_linux_zonal_zephyr_probe.sysml)
selects Linux for `centralCompute.operatingSystem` and Zephyr for
`zonalCompute.environment.operatingSystem`. The Android guest stays on the
central stack. The probe reuses the vehicle sensing and capability choices.

The combination must be **valid but not admitted**. The central stack matches
the S-CORE alternative. The deferred vehicle runtime family must still block
admission, even if individual choices also block it. The model names the two
owners of the variants. It assigns no software to a board or controller.

The runner evaluates the probe separately because it connects two families
that have independent receipts. It adds neither file to the API round trip,
the committed receipts or the configurator. It generates no product model.
Inspect `compute_probe` in `authority/authority-run.json` for the decision,
family correspondence and failures. Offline receipt replay alone does not
exercise this probe.

## The authority job

[`privileged-ple-authority.yml`](../../.github/workflows/privileged-ple-authority.yml)
runs on maintainer dispatch and on same-repository pull requests from
allowlisted authors. Pull requests trigger it when they touch these models,
their runner, their tests, the PLEML pin, the committed receipts, or any
document the receipts bind. This includes SysML files under
`textual-notation-of-model/packages/shared-assets/`. A change there triggers
the check even if no feature selection changes. The structural digest
determines whether the shared asset needs a new receipt. On the exact head,
the job performs these steps:

1. Install PLEML 1.1.1 with the production Sysand lock
   ([provisioning](pleml-provisioning.md)). Byte-check it against the committed
   record of its release tag before any step reads it.
2. Run the unlicensed model, runner, and workflow tests.
3. Validate the model roots (including the PLEML files) and the fixtures with
   the licensed `syside check`.
4. Serialize them once with the production export options
   ([`run_ple_authority.py`](../../scripts/run_ple_authority.py)) and validate
   the governed scope as production does. Build the authority bundle without
   the compute probe. Include the other PLEML files, shared-asset supersets,
   governed scope, derivation kernel, requirements kernel and library.
   Stakeholder needs and system requirements both use `requirement`. The
   evaluator follows their types in the requirements kernel so that a need
   does not count as a system requirement. A short name cannot tell them apart.
   Kernel definitions classify obligations. A feature or a derived variant
   cannot select those definitions as shared assets.
   A verification case follows the requirement usage it verifies, not the
   definition that types the usage.
   Both kernels, the library and the scope require full file digests.
   An alternate source label does not remove this check from the pinned files.
5. Import the bundle into an ephemeral SysML v2 API and verify the full-payload
   readback (the API round trip).
6. Hand the bundle to the evaluator entry point, `write_receipts` of
   `scripts/run_pleml_configuration_evaluation.py` (ADR 0022, step S2). It
   writes the compressed elements and one receipt per feature model.
7. Run both committed-receipt checks with the evaluator's own functions, and
   fail when either fails. `compare_with_committed` requires committed elements
   to equal the fresh ones. Only the run's provenance, recorded beside the
   elements, may differ. `replay_committed` re-evaluates them from those
   elements and requires the evaluation to reproduce byte for byte. This
   catches an edited verdict over genuine elements. A code-identity difference
   is recorded as an advisory, not a failure.
8. Add the compute probe to a separate bundle from the same serialization.
   Compare its selections, variants, owners and rules with the S-CORE reference
   and NXP/Zephyr candidate. Fail on any difference or unexpected admission decision.
9. Run the receipt test on the exact head after the runner, never before
   serialization. A document change leaves committed receipts stale until fresh
   receipts from a run are committed. The test must not stop the run that
   writes them.

The library document of the bundle is labelled by its repository path,
`LIBRARY_PATH` of `de4sdv/semantic/pleml_package.py`.

## Receipts

The receipts and their compressed elements sit in
[`feature-models/receipts/`](../../model-based-product-line-engineering/feature-models/receipts/)
in the evaluator's format: `pleml-feature-models.elements.json.xz` and one
`<feature-model file stem>.receipt.json` per root feature model. Committing
receipts was approved on 2026-10-19. Unlicensed CI re-runs the evaluator on the
committed elements
and refuses a receipt that is stale by digest or does not reproduce. Each
receipt binds every bundle document by digest. A change to a feature model,
configuration, governed scope, either kernel or the library makes the receipt
stale, even if only the prose changes. For shared assets with a structural
digest, a prose-only change gives an advisory instead.

- When a document change makes the receipt stale, use the fresh receipts and
  elements from `authority/receipts/` in the authority job's evidence.
- When only the evaluator changes what it reports, the replay fails; refresh
  the receipts offline with
  `python scripts/run_pleml_configuration_evaluation.py refresh <receipt>...`.
  If a refresh would change a verdict, derived variant, or admission, it writes
  nothing unless `--accept-verdict-changes` is passed. Such a change is a
  rollback trigger and needs a reviewed decision, never a silent rewrite. A
  code change that still reproduces every receipt only adds an advisory.

Both the job and the public CI sync and byte-check the pinned PLEML package
before the replay, which reads the installed library.

A receipt binds by content, never by a commit:

- the digest of every document of the bundle;
- the digest of the elements file and of its content;
- the pinned PLEML release;
- the evaluator's code record.

Its `provenance` names the commit of the licensed run whose bundle it was
written from. That record is informational only, because a rebase or a squash
merge may leave the commit unreachable. Authenticity does not rest on it:
every licensed run at a later head serializes afresh and requires the
committed elements to equal its own (`compare_with_committed`).

The unlicensed checks are:

- [`test_ple_authority_model.py`](../../tests/test_ple_authority_model.py): the
  production surface, feature-model shape, agreement and complement checks,
  closed world, admission, bindings, correspondences, and configurations.
- [`test_ple_authority_runner.py`](../../tests/test_ple_authority_runner.py)
  and
  [`test_ple_authority_workflow.py`](../../tests/test_ple_authority_workflow.py).
- [`test_ple_authority_receipts.py`](../../tests/test_ple_authority_receipts.py):
  the committed receipts, including their files, digests, sources, verdicts,
  and offline replay.

They read the model text: the closed-world and admission checks evaluate the
stated semantics on it, and the other checks pin its shape. Licensed
validation is the validator, and the evaluator owns the semantics.

## The configurator

The configurator writes the projections from the receipts. Running
`python tools/configure_variant.py --receipt <receipt> --configuration <name> --format pleml`
replays the receipt and generates the projection for one valid configuration of
the served model. It labels each selection outside the projection by its PLEML
feature path, and the members of a group by their feature names. It refuses to
project a fixture (exit 2); `--check-only` reports a fixture's verdict. Each
committed projection regenerates from its receipt byte for byte. The public
CI replays every committed receipt
(`python scripts/run_pleml_configuration_evaluation.py replay ...`). A
projection is a derived product model, and an increment can complete it in a
configured product ([product models](../../model-based-product-line-engineering/product-models/README.md#derived-product-models-and-configured-products)).

## The parity probes

`fixtures/parity-probes/` holds 17 PLEML configurations outside the authority
roots. Ten restate the probe selections of the retired PLE-S record, and seven
probe the closed world. Those seven cover the four unsupported
application-middleware pairs, one hand-picked adapter, and the two allowed
pairs that no other configuration exercises. Those two allowed pairs are
Openpilot with Eclipse S-CORE and Apollo without middleware.

Since INC-MW-011 phase 9, every probe except the one with no integration mode
selects a guest side. The two AAOS SDV pair probes put the partner in a guest
under KVM. The mixed derived-set probe mixes no middleware with an AAOS SDV
guest. Because a new configuration needs licensed serialization, the authority
job serializes the probes into the receipts like the invalid fixture.
[`test_ple_authority_receipts.py`](../../tests/test_ple_authority_receipts.py)
pins the verdict of each.

From step S4 to step S7, the parity check (`scripts/check_pleml_parity.py`)
compared the receipts with the YAML path on 25 rows. Those rows covered the 8
files of `feature-configurations/` and the 17 probes. Each row compared
validity, reasons, derived variants, and the normalised projection body. Every
run required the plan's histogram: 16 `equal`, 8 `both-reject`, 1
`not-expressible`, and 0 `defect`. The check, the YAML path it ran and the
retained PLE-S record whose probe selections it froze retired at S7. The
rollback tag `pleml-yaml-authority-final` keeps them as they were before the
switch, and the Git history keeps the versions that S7 deleted.

## Evidence records

The `evidence` block of a Bill-of-Features was not a feature selection.
Since the Bills-of-Features retired at S7, it is an evidence record per
configuration, `feature-configurations/evidence/<file stem>.yaml`, with the
configuration's file stem in kebab case. The records keep the schema of the
block (a status, plus artifacts with an id and a path) and its integrity
rules, which
[`test_configuration_evidence_records.py`](../../tests/test_configuration_evidence_records.py)
applies. Four configurations have one: the AAOS-integrated member and the
three execution-environment configurations.

## History

The PLE-S scope-alignment experiment is retired; these models supersede it.
Its record stays in [`ple-s-scope-alignment.md`](ple-s-scope-alignment.md).

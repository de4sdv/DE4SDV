# PLEML configuration evaluation

ADR 0022 makes PLEML the configuration-validity authority of the DE4SDV feature
models and leaves the evaluation to DE4SDV. PLEML defines no derivation, and
the pinned serializer does not evaluate constraint bodies. This page states what the
evaluator decides, the model shapes it accepts, and how its receipts are kept.
Nothing here is qualification or compliance evidence, and no PLEML expression is
ever executed natively.

## What it decides

`de4sdv/semantic/pleml_configuration.py` reads serializer and API element objects
only (ADR 0011). For each feature tree it decides:

- **features and groups.** A feature that sibling features subset is a group. Its
  multiplicity bounds the number of selected members: `[1]` means exactly one,
  `[1..*]` at least one.
- **configurations.** A setting `[1]` selects a feature and `[0]` deselects it. An
  omitted optional feature is deselected, and an omitted mandatory one is
  selected. Every bound of every feature and group is checked, as is that a
  configuration owns only features. As the library documents, each selected
  feature binds no later than the configuration, which binds at Development. So
  a later-bound feature rejects only the configurations that select it. This
  holds at any depth (see [Nested features](#nested-features)).
  Metadata, such as `ProductModelProjectionName`, annotates a configuration and
  is not one of its entries.
- **constraints.** `requires`, XOR and `implies` keep the semantics that the
  library documents, read from the `FeatureOperand` operands. They apply
  wherever their owner and operands sit in the tree (see
  [Nested features](#nested-features)).
- **feature bindings.** Each `#FeatureBinding` names one shared-asset target
  and one feature. Variation targets bind every variant once to the members of
  one exactly-one group. Bound features bind at Development. For a projection,
  each bound or derived variation needs one unambiguous path from a root.
  A `#FeatureBinding` cannot target a derived variant.
  `#DerivedVariantBinding` links pair-specific shared-asset elements
  to one derived variant ([ADR 0027](../architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)).
  A requirement can also depend on its subject. For example, the receipt
  reports `derived-variant+subject` when both the derived variant and the
  subject constrain the requirement. This is one link, not two. For both
  `direct` and `derived-variant`, the report names the first applicable
  condition in this order: subject, verified requirement, container.
  The evaluator still checks all applicable conditions. A subject adds no
  condition if it inherits only the condition of the requirement or case
  that names it. This also applies through a typed part.
- **derivation.** A `DerivedVariation` dependency names a shared-asset variation
  and its source groups, and each `DerivationRule` dependency names one variant
  and its premises. The agreement check is total over every source pair:
  exactly one rule or exactly one pair exclusion. A valid configuration derives
  exactly one variant per derived variation; no matching rule, or several,
  rejects it. A rule result must reach the same shared root by the same
  path as a directly bound choice at that location. A matching name on a
  method definition does not establish that path.
- **admission.** The governed scope of ADR 0014 stays the admission authority,
  so a valid configuration may still not be admitted. Admission requires
  validity: an invalid configuration is never admitted. Its admission record
  says why, and keeps what the correspondences of its features decide (see
  below).

## Nested features

DE4SDV evaluates the documented semantics over every feature of the tree.
PLEML's expressions test only the direct suboccurrences of the configuration.

The two readings differ for a nested feature. In SysML v2, a setting that
nests in another setting is a suboccurrence of that setting, not of the
configuration. So a literal reading does not count a nested feature as part of
the configuration.

In the DE4SDV feature models, every constrained feature sits under a grouping
feature, such as `platformStack` or `environment`. A literal reading would make
every constraint an empty check. No constraint would ever reject a
configuration.

The library's documentation says that a constraint checks whether a feature is
part of the configuration. It also says that features nest. The evaluator
follows that text. The library's examples and tests use flat trees, so they do
not decide between the two readings. The library's maintainers have not
confirmed this reading.

The same reading applies to the binding time of each selected feature and to
the rule that a configuration owns only features. The test cases in
`tests/test_pleml_configuration.py` test the reading. Their tree has a
`requires` and an XOR constraint whose owners sit three levels below the root.
Each operand sits in another branch. Both constraints apply when their owner is
selected. Neither applies when the owner is deselected, omitted or under a
deselected feature. An empty operand B is refused. Other cases check the
binding time and the features-only rule below the root.

## Parts inside optional assemblies

A feature can select parts in more than one assembly. For named parts that
the evaluator reaches from a declared projection root, an absent assembly
cannot supply a part. This applies to parts inside the assembly usage and
to parts that its definition supplies. For example, a winter option can
still select a cab heater when the product has no sensor to heat. The option
stays selected. The sensor heater, its requirement and the case that verifies
it are inactive.

If several projected usages share a definition, a requirement on an unbound
part of that definition can still apply through another active usage. A
selected variant can supply that part if its assembly is present. This does
not create a second path for a redefinition in the generated product. A
part can be active in the variant while its optional slot in an absent
assembly resolves to `[0]`. The evaluator rejects a binding on a part with
multiple projection paths.

## Admission

A correspondence is a dependency of the tree that carries no binding,
derivation or configuration role. Its one client is a feature, or the tree
definition for the whole family. Each supplier is a governed-scope element: an
admitted alternative of Vehicle Platform Integration Mode, common content, or a
reference-only, deferred, or excluded element. The production scope validator
reads that classification. A correspondence is refused when a grouping feature
is its client. It is also refused when it names an element outside the scope's
classification. A derived realization is refused too because it corresponds to
its alternative instead.

A configuration is admitted when all of these hold:

- it is valid. An invalid configuration is not admitted, and the first reason
  of its admission record names its reason classes ("invalid configuration:
  ...");
- grouping features carry no admission, and a group feature's correspondence
  only classifies its variation point;
- every selected choice or leaf has a correspondence that is an admitted
  alternative or common content. One without a correspondence is not in the
  governed scope. A family correspondence counts for every configuration of
  its tree;
- the selection realizes exactly one admitted alternative, and in every group
  where a member corresponds to that alternative, it selects such a member.
  The alternative is read by intersection
  ([ADR 0023](../architecture-decisions/0023-admit-score-integrated-aebs-reference-member.md),
  decision 4). Each selected choice or leaf with an alternative correspondence
  contributes its set of alternatives. If the family corresponds to an
  alternative, it contributes its set too. The realized alternative is the one
  all these sets share. A selection with no set, or whose sets share no
  alternative or more than one, is not admitted. The reasons keep their texts:
  "realizes no admitted alternative" when there is no set. Otherwise the reason
  is "realizes more than one admitted alternative: " followed by every
  alternative that any of them corresponds to. `alternatives_realized` lists the
  paths per alternative for every alternative correspondence, so it can name an
  alternative the configuration does not realize. The realized one is
  `alternative`;
- every choice or leaf that corresponds to a common element is selected. A
  choice is exempt where the alternative's derived realization selects another
  member of its group, because the feature model has one slot there. Common
  content no feature corresponds to is outside the selection surface.

On the feature models this admits three member configurations: standalone
(`aebsAutowareLinuxLidarCamera`), AAOS-integrated
(`middlewareAutowareAAOSSDVReference`), and S-CORE-integrated
(`middlewareAutowareSCOREReference`). It admits neither the reference examples
nor the two execution environment families.

### Scope of a composed feature tree

Selecting a sub-tree also selects its family's scope, even when the usage
only groups features. Admission checks the definition and the usage
separately. For example, a vehicle can select a central Linux host and a
zonal controller with its own operating system. If the controller's family
is deferred, the combination can be valid but cannot be admitted. An
admitted choice on the controller does not override that decision.

An unselected sub-tree contributes no family correspondence to admission.
The rules for common content and derived realizations still apply.
The report keeps `feature` null for a family correspondence. For a composed
family, `family_id` identifies the definition and `family_path` names its
usage in the parent tree.

Include each composed definition in the evaluated model documents.
The evaluator rejects composition across the System 1 and System 2 boundary,
even for an optional sub-tree. An exclusion marks the tree that declares
the corresponding feature, not every tree that uses it.

### Identity

Identity follows ADR 0011:

- A library definition is recognised by its metatype, its declared name and the
  library's source document.
- A kernel definition is recognised only by the validated binding of its
  ontology class. `validate_ontology_bindings` binds the six classes of
  `de4sdv_product_line_derivation.sysml` (`DerivedVariation`, `DerivationRule`,
  `DerivedVariantBinding`, `ProductModelProjection`,
  `ProductModelProjectionName`, and `UnassignedBindingTime`) by metatype,
  declared name, and source file, as ingestion does.
- A same-named definition in another document is refused, not ignored.

## Accepted model shapes

The evaluator refuses anything outside these shapes:

- **trees.** A `#featureTree occurrence def` owns the features. The feature model
  names the definition through `#featureTree occurrence name : Definition :>
  featureTrees;`, a typed usage without a body. A tree usage that owns its
  features, the library's own form, is accepted too;
- **features.** Every tree feature carries `#feature` and an explicit
  multiplicity. Group members are `[0..1]` siblings of their group, and a member
  that is itself a group is refused. The only value a tree feature may carry is
  `default null`. A feature, and a setting, is typed by the library's `Feature`
  only, never by a product-line characteristic;
- **configurations.** A configuration is `#featureConfiguration occurrence name :
  Definition :> featureConfigurations`, typed by its tree definition, in a file
  of its own. One that subsets a tree usage with a body is accepted too, and one
  typed by no tree is refused. Settings state their multiplicity and
  may nest inside the setting of their owning feature. A group setting may list
  its selected members as its value, and the list must agree with the member
  settings;
- **constraints.** A constraint subsets or redefines exactly one of
  `requiresFeatures`, `xorFeatures` and `impliesFeatures`; the library declares
  each base with multiplicity `[*]`. Each named constraint is a constraint of its
  own and keeps its own short name. Its operands are `new FeatureOperand(A, B)`,
  and operand A of a requires or XOR constraint is its owner, either `that` or
  the owner itself;
- **metadata.** Metadata is read only where the annotated element owns it, as
  `#M` or `@M` inside its body. Consumed metadata placed with a package-level
  `about` annotation is refused, never ignored. A feature model can carry
  one `ProductModelProjection` per shared-asset root. A configuration can
  carry one `ProductModelProjectionName`. A feature may carry `UnassignedBindingTime`
  unless a binding, derived variation or rule names it. A feature that carries
  `UnassignedBindingTime` never redefines `bindingTime`;
- **derivation.** A `DerivedVariation` or `DerivationRule` dependency has exactly
  one client. Each premise of a rule is a direct sub-feature of a distinct source
  feature, and supplier order carries no meaning. A rule whose variant no single
  derived variation names is refused;
- **dependencies.** Every dependency of the model documents is read by exactly
  one feature tree, and none is skipped. A binding, derived variation, rule,
  derived-variant binding, or correspondence with an empty endpoint list is
  refused. So is one that names no valid tree feature or derived variant.
  Examples include a non-feature premise or source, a `#FeatureBinding` on a
  derived variant, and a correspondence from a non-feature element. A
  correspondence needs the governed scope among the evaluated elements;
- **exports.** The production export's options are the accepted ones. Implied
  relationships carry nothing authored, so they are neither refused nor read.
  Document order comes from the ordered ownership properties, never from the
  order of the element list.

## Projecting several roots

Use one `ProductModelProjection` for each shared definition that the product
must specialize. `packageName` names its owning package. `ownerName` names
that definition, not an individual variant. `label` describes the projection.
The bindings and derivation rules select the content, not these names.

In the [synthetic example](../../tests/test_pleml_mbple_stage2.py), one
feature selects a pedestrian detector and its requirement. The unified writer
specializes the requirement root and the vehicle root in one package. It
imports `PLEML::FCFGB` and writes `@FCFGB` to identify the configuration.
Both optional usages resolve to `[1]` when selected and `[0]` when excluded.
The configuration supplies one base name, not one name per root.

A single-root legacy projection does not become a unified product merely
because the writer supports this format. Check the roots, the feature
configuration and the generated specializations against the same receipt.
Admission remains a separate decision.

## Receipts

The licensed authority job serializes the PLEML models once, with the
production export's options, into one export bundle. Its source manifest names
every document, and marks the model documents with the roles
`pleml-feature-model`, `pleml-feature-configuration` and `pleml-fixture`. The
PLEML library carries the pinned package's path,
`pleml_package.LIBRARY_PATH`. The job then hands the bundle to one entry
point, the function `write_receipts` or the `receipts` command. It writes one
compressed elements file and one receipt per feature model. A receipt covers
its model's documents, and records the verdicts, the derived variants, the
admission and the input digests:

```bash
# The authority job, after its licensed serialization: write
# pleml-feature-models.elements.json.xz and <feature-model file stem>.receipt.json.
python scripts/run_pleml_configuration_evaluation.py receipts \
  --bundle "$RUNNER_TEMP/authority-elements.json" \
  --serializer-version 0.10.3 --executor-revision "$(git rev-parse HEAD)" \
  --out "$RUNNER_TEMP/pleml-receipts"

# Any machine: re-run the evaluator on the committed elements.
python scripts/run_pleml_configuration_evaluation.py replay <receipt>...

# Any machine: rewrite receipts from their intact elements when they no longer reproduce;
# a verdict, derived-variant or admission change needs --accept-verdict-changes.
python scripts/run_pleml_configuration_evaluation.py refresh <receipt>...
```

Every receipt binds the PLEML release the production lock pins: its version,
tag commit, path and digest. A bundle with another library is refused, and a
receipt refuses to replay when the library is missing or the package is
re-pinned. A bundle without the governed scope is refused too, because every
receipt records the admission. The run's provenance (the executor revision and
the bundle's commit) sits in the receipt beside the elements, never inside
them. So the same serialization on another commit gives the same elements file.
`pleml_receipts.compare_with_committed` is the comparison the licensed job runs
against the committed receipts.

A receipt never depends on where it was cut. References are element
identities. A serializer URI's resource path depends on the checkout and where
the library is provisioned, so the elements file keeps none. A bundle element
carrying one is refused. A receipt cut on the licensed
runner replays the same in unlicensed CI and locally.

`replay` refuses a receipt in any of these cases:

- its elements differ from the recorded digest, even by an edit that changes
  no verdict;
- a source document changed after the serialization. The receipts of one
  bundle bind all of its sources, so one edited document makes them all stale;
- the pinned library is missing, or the package pins another release;
- its evaluation (verdicts, derived variants, admission) does not reproduce
  byte for byte from the committed elements;
- its evaluation records integrity errors.

Reproduction is the only code check. A receipt records the digests of the
PLEML-owned code it was evaluated with (the evaluator, the receipts, the
package record and the CLI) as provenance. Shared production modules stay
outside that record, and so does the configurator, which only reads the
receipts. When other code still reproduces
the receipt, the receipt holds and `replay` reports the difference as an
advisory. When it does not, `refresh` rewrites the receipt from its intact
elements and records the new code. It lists every change of a configuration's
validity, reason classes, derived variants, or admission. When any changes,
`refresh` writes nothing unless `--accept-verdict-changes` is passed: a verdict
change is a rollback trigger, never a silent rewrite. `pleml_receipts.replay_committed`
and `replay_receipts` return the failures as a list, empty when every receipt
holds, and the `replay` command calls them.

Replay works offline, so it cannot tell an edit that rewrites an elements file
and the digests of its receipts. The licensed comparison on every head that
carries receipts closes that gap, together with the review of the committed
diff.

`receipts --compare <directory>` refuses when the fresh elements differ from
the committed receipts' elements.

Until step S7 the receipt format (`de4sdv.pleml-configuration-receipt/v1`)
also carried a shadow section computed against the YAML catalogue with the
configurator's own parser. It held each feature's catalogue path, the
allowed-list complement check, and the row-by-row comparison with the
catalogue's rule table. The parity check compared the receipts with the YAML path through
primitives of `de4sdv/semantic/pleml_receipts.py`. Both retired with the YAML
at S7. The receipt format since S7 (`/v2`) has no shadow section. The
complement check reads the reviewed allowed lists from the rationale in the
SDV feature model (`tests/test_ple_authority_model.py`). The writer reads its
inputs from the evaluated configuration (`writer_inputs`): the projection name,
the folded description, and the explicit optional states.

The selected variant supplies members of its own type and of the variation's
type. An independent requirement usage, a locally bound assembly or a
separate `require` reference can keep a requirement active when another
route is absent. An assumption cannot supply that route. A path that only
another feature tree controls cannot add or remove a local obligation.
A subject can constrain a requirement without supplying its enclosing part.
For example, a requirement inside an optional assembly can refer to a
signal that every product has. The signal does not select the assembly.
If the assembly supplies the subject instead, that subject cannot give
the requirement a second route around the assembly.
For example, a spare can supply a signal without supplying the specific
subset that the requirement owns. A check that needs that subset cannot
activate the requirement by referring back to it. If a selected spare
supplies the actual subject, the obligation can apply through that spare.
It remains conditional unless an independent route needs no selection.
Once the check has independent support, the requirement can refer to a
part it owns. For example, an alert can use a reading from its own unit.
A disabled backup of the same type does not remove that reading. A feature
that disables the unit's type does. If a holder also uses `require` to refer
to a component it owns, the reference does not replace the owned path.
If one check requires a second check, the second still needs its own input.
It cannot supply that input by requiring a peer that inherits the same
signal. An independent supplier of that signal can enable the second check.
The receipt attributes the enclosing choice to the container.
It attributes a choice to the subject only if the subject adds a condition.

A requirement with only a short name follows its container but does not
add a path for the writer to redefine.

The default format (`auto`) and `--format pleml` both reproduce the
committed product models. The `@FCFGB` annotation identifies the
configuration and feature model.
Admission is a separate decision in the receipt.

Use `--format legacy` only for flat part models. One shared-assets document
can still contain an optional part or a nested selection. The flat writer
cannot express those decisions or preserve a root other than a part
definition. It also omits the lists of active requirements and verification
cases. The configurator rejects legacy output when the model needs these
decisions or either list has entries.

If a member imports a part by the configuration's projection name, declare
that part as the first projection root. It keeps its name when you add a
second root. For example, `Sample` stays `Sample` and a second part from
`Sensors` becomes `Sample_Sensors`. The order of root declarations matters
even when the writer prints requirements first.

If a generated definition would hide a shared root, the writer names the
root with its package, for example `Other::Sensors`. It rejects duplicate
definition names and conflicts with a required package or `FCFGB`.

For unified output (`auto` or `--format pleml`),
the configurator checks `OnlyRedefinedFeatures` before it writes the model.
Each projected root may redefine only the paths in its receipt and their
enclosing usages. A `[0]` usage excludes its descendants. The writer checks
the keyword at each level of a path. It writes `perform action` for a
`PerformActionUsage` and `action` for an `ActionUsage`. These keywords
are not interchangeable. The former keeps the performance referential.
If a path omits an enclosing keyword,
the writer uses the selection for that usage or the keyword from another
path to it. It defaults to `part` only if neither supplies a keyword.
It rejects conflicting keywords, new members, duplicate or missing paths,
and changes to a selection. The writer uses the same selections for the
checks, the comments and the generated members. It validates paths before
formatting comments and emits only the member blocks that it checked.
Syside still has to resolve the redefinitions against the
shared assets. The check does not change admission or convert legacy
projections.

The evaluator and the writer require one shared definition for each
projection root. They use the package and owner together. They reject a
missing definition, two matching definitions, or a repeated root in the
same feature model. A method definition cannot supply a product root.
The writer checks the type of each root before it selects a format. It
rejects a missing or unsupported type instead of assuming a part.

Each reason of an evaluated configuration records where it applies as data
beside its prose. `features` lists the tree features it names. For a
hand-picked derived variant, `variations` names the derived variation it chooses.

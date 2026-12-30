/*
 * DE4SDV product-line derivation semantic kernel.
 *
 * Metadata definitions that a feature model and its configurations apply:
 * the shared-asset variations that no configuration selects (derived
 * variations), the rules that derive their variants, the product-model
 * projection roots, the base name for each configuration's product model,
 * and the features whose binding time is not yet decided.
 *
 * In these definitions a feature is a feature of a PLEML feature model, not
 * the ontology class Feature (kernel ProductLineFeatureCandidate), as the
 * ontology classification of ADR 0022 decision 8 states.
 *
 * The definitions annotate native SysML v2 variations, dependencies and the
 * occurrences of a feature model. They declare no variation-point part
 * definition and no selection record, and they import no PLEML package
 * (ADR 0022 confines PLEML imports to the feature models). Kernel identity
 * follows ADR 0011: each definition is an ontology class that ingestion binds
 * by metatype, declared name and this source file.
 *
 * Authority: since the switch of ADR 0022 the PLEML feature models and the
 * derivation rules that apply these definitions are the derivation authority
 * (ADR 0022 decision 4). The YAML catalogue and the configurator's
 * derived_asset_selections were a non-authoritative shadow until step S7
 * retired them. Only the feature models and their configurations apply these
 * definitions: a repository test refuses any other file of the model roots
 * that imports this package or applies them.
 */

package DE4SDV_ProductLineDerivation {
  private import ScalarValues::String;

  metadata def DerivedVariation {
    doc /* Declares that a shared-asset variation is derived: no configuration selects its
         * variant, and its derivation rules derive the variant from the selected features
         * of the feature model. Applied to a dependency with exactly one client, the
         * variation, whose suppliers are its source features: the features of the feature
         * model whose selected alternative the rules condition on. Supplier order carries
         * no meaning. A valid configuration derives exactly one variant of the variation:
         * exactly one of its rules must match, and a configuration that matches no rule or
         * several is rejected. A derived variant is never a feature and never a manual
         * product choice, so a feature binding or configuration entry that targets one is
         * refused. The short name of the dependency is the stable identity of the
         * derivation. Feature here means a feature of a PLEML feature model, not the
         * ontology class Feature. */
    :> annotatedElement : SysML::Dependency;
  }

  metadata def DerivationRule {
    doc /* A rule that derives one variant of a derived variation. Applied to a dependency
         * with exactly one client, that variant, whose suppliers are the premises: one
         * premise per source feature of the variation, each a direct sub-feature of a
         * distinct source feature, that is, a feature of the feature model with an
         * authored subsetting of it. Supplier order carries no meaning. The client is a
         * variant of a variation that exactly one derived variation names; a rule without
         * one is invalid. The rule matches a valid configuration that selects every
         * premise; derivation applies to valid configurations only. */
    :> annotatedElement : SysML::Dependency;
  }

  metadata def DerivedVariantBinding {
    doc /* Binds a shared-asset element to one variant of a derived variation (ADR 0027
         * decision 5). Apply this metadata to a dependency with one shared-asset element
         * as client and one derived variant as supplier. The element belongs to a member
         * product when a derivation rule derives that variant for the valid
         * configuration. Each shared-asset element carries at most one feature binding
         * or derived variant binding, never both. Feature here means a feature of a
         * PLEML feature model, not the ontology class Feature. */
    :> annotatedElement : SysML::Dependency;
  }

  metadata def ProductModelProjection {
    doc /* Each annotation describes one shared-asset root. A feature model
         * can carry multiple projections, one annotation per root. Each root
         * is a part, requirement, action, occurrence, item or port definition.
         * The unified writer emits one product model per configuration. Its
         * package carries @PLEML::FCFGB and a specialization of each root.
         * The names identify nothing on their own: packageName and ownerName
         * must agree with the shared assets in the evaluated model. A bound
         * variation must have an unambiguous path from its root. */
    :> annotatedElement : SysML::OccurrenceDefinition;
    :> annotatedElement : SysML::OccurrenceUsage;
    attribute packageName : String {
      doc /* The package that owns the shared-asset root. */
    }
    attribute ownerName : String {
      doc /* The definition that the product model specializes for this root. */
    }
    attribute label : String {
      doc /* The projection label in the generated text. */
    }
  }

  metadata def ProductModelProjectionName {
    doc /* Configuration metadata: the base name for the product model. The
         * unified writer derives the package name and the names of the root
         * specializations from it. This annotation belongs to the
         * configuration and is not one of its features. */
    :> annotatedElement : SysML::OccurrenceDefinition;
    :> annotatedElement : SysML::OccurrenceUsage;
    attribute partDefinitionName : String {
      doc /* The base name for generated definitions, including non-part roots. */
    }
  }

  metadata def UnassignedBindingTime {
    doc /* Feature metadata: the binding time of the annotated feature of the feature model
         * is not yet decided. The feature keeps its default binding time, and no
         * configuration verdict depends on the annotation. An annotated feature does not
         * redefine bindingTime; a feature that does both is refused. A feature that a
         * feature binding, a derived variation or a derivation rule names has a decided
         * binding time, so it never carries this annotation. Feature here means a feature
         * of a PLEML feature model, not the ontology class Feature. */
    :> annotatedElement : SysML::OccurrenceDefinition;
    :> annotatedElement : SysML::OccurrenceUsage;
  }
}

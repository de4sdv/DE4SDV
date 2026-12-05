/*
 * DE4SDV reusable method-governance concern and viewpoint kernel.
 *
 * This package contains only DE4SDV-specific method-governance viewpoints
 * that are not part of GfSE SAF. SAF viewpoints are in the separate
 * SAF_Viewpoints package.
 *
 * Method-governance viewpoints (increment framing, product-line
 * classification, regulatory scope) address DE4SDV workflow concerns:
 * increment boundaries, product-line classification discipline, and
 * regulatory visibility without compliance claims. These do not map to
 * any published SAF viewpoint.
 *
 * Note: this package uses a distinct top-level package name instead
 * of nested `DE4SDV::Methods::*` because the current SysIDE validation path
 * reports repeated top-level `DE4SDV` package declarations as shadowed rather
 * than namespace-merged across files.
 */

package DE4SDV_MethodViewpoints {
  doc ViewOntologyDefinition /* A representation produced according to a viewpoint for stakeholder review. */
  comment about ViewOntologyDefinition /* Native SysML view remains the representation; documentation is not a publication,
   * renderer or conformance result. */


  doc ViewpointOntologyDefinition /* A specification of stakeholder concerns, conventions, and expected view content. */
  comment about ViewpointOntologyDefinition /* Native SysML viewpoint definitions remain the representation; existing DE4SDV/SAF
   * selections and their provenance remain unchanged. */


  doc ConcernOntologyDefinition /* An interest or issue that matters to a stakeholder and motivates views, needs,
   * requirements, or evidence. */
  comment about ConcernOntologyDefinition /* Native SysML concern definitions/usages remain the representation; no local generic
   * Concern type or additional satisfaction claim. */


  /* Native grounding records: the normative SysML Systems Library carries
   * these concepts; DE4SDV copies no library type. */
  comment about ViewOntologyDefinition /* Grounding: Systems Library Views package, abstract view def
   * View (every view definition specializes it; view usages expose model content and
   * are checked through viewpointSatisfactions). Concrete DE4SDV/SAF view usages are the
   * model representation. */
  comment about ViewpointOntologyDefinition /* Grounding: Systems Library Views package, abstract
   * viewpoint def ViewpointCheck (base of every viewpoint definition; viewpointChecks is
   * the base feature of viewpoint usages). DE4SDV method viewpoints in this package and
   * SAF_Viewpoints specialize it natively; no generic DE4SDV Viewpoint type exists. */
  comment about ConcernOntologyDefinition /* Grounding: Systems Library Requirements package, concern
   * def ConcernCheck (base of every concern definition; concernChecks is the base feature
   * of concern usages; viewpoints frame concerns natively). DE4SDV method concerns in this
   * package specialize it natively; no generic DE4SDV Concern type exists. */


  private import Views::*;

  concern def ProductLineCapabilityClassificationConcern {
    require constraint {
      doc /*
       * Product-line engineers need model content to show which characteristics
       * distinguish member products: the feature candidates an increment adds
       * (the feature-model delta), with their variability decisions and
       * deferred variability decisions. Core elements are common by default and
       * get no record.
       */
    }
  }

  concern def RegulatoryScopeWithoutComplianceClaimConcern {
    require constraint {
      doc /*
       * Compliance engineers need regulatory anchors, source assumptions,
       * missing evidence, and scope boundaries to be visible, and reviewers
       * need them shown without implying compliance, certification, or type
       * approval.
       */
    }
  }

  concern def IncrementBoundaryConcern {
    doc /*
     * A concern that separates the phases of an increment's work. It is not a
     * concern of the increment's engineering scope, so a boundary concern
     * alone does not open Phase 1.
     */
    require constraint {
      doc /*
       * Reviewers need each increment to separate framing, operational context,
       * needs, requirements, functional modeling, logical realization,
       * physical/software realization, and evidence work.
       */
    }
  }

  concern def ProductLineConfigurationConcern {
    require constraint {
      doc /*
       * Product-line engineers need the native SysML v2 variation and variant
       * structure in the model to be visible, so that configured choices can be
       * checked against the feature models and feature configurations under the
       * authority of ADR 0022.
       */
    }
  }

  concern def ProductModelAssemblyConcern {
    require constraint {
      doc /*
       * Product-line engineers and systems engineers need a composite product
       * model's assembly of shared assets (platform stack, sensing, feature
       * realization) and its product-level trace links to be visible, so that
       * the composition can be checked for completeness and correctness against
       * the selected configuration.
       */
    }
  }

  concern def VerificationCaseDefinitionConcern {
    require constraint {
      doc /*
       * Verification engineers and systems engineers need each verification
       * case in a reviewable table showing its identifier, verified
       * requirement, method, scenarios, criteria, and status.
       */
    }
  }

  viewpoint def IncrementFramingViewpoint {
    require constraint {
      doc /*
       * An increment framing view shall show the selected stakeholder
       * concerns, system layers, scope boundary, deferred scope, and
       * decision guardrails for the current increment.
       */
    }
  }

  viewpoint def ProductLineClassificationViewpoint {
    require constraint {
      doc /*
       * A product-line classification view shall show the feature candidates an
       * increment adds (the feature-model delta), with their variability decisions
       * and deferred variability decisions, before downstream functional modeling
       * starts. Core elements are common by default and get no record.
       */
    }
  }

  viewpoint def RegulatoryScopeViewpoint {
    require constraint {
      doc /*
       * A regulatory-scope view shall identify regulatory anchors, source
       * assumptions, scope boundaries, and missing evidence while explicitly
       * avoiding unearned compliance, certification, or type-approval claims.
       */
    }
  }

  viewpoint def ProductLineConfigurationViewpoint {
    require constraint {
      doc /*
       * A product-line configuration view shall expose native SysML v2
       * variation and variant elements in the model so that configured
       * choices can be reviewed against the feature models and feature
       * configurations. The view frames the variation structure;
       * configuration decisions stay with the authority of ADR 0022.
       */
    }
  }

  viewpoint def ProductModelAssemblyViewpoint {
    require constraint {
      doc /*
       * A product-model assembly view shall expose how a composite product
       * model assembles shared assets (platform stack, sensing, feature
       * realization) and its product-level trace links, so that the
       * composition can be reviewed for completeness and correctness
       * against the selected configuration. The view frames the assembly
       * and trace structure; variant selection stays with the authority of
       * ADR 0022 and the projections generated from it.
       */
    }
  }

  viewpoint def VerificationCaseDefinitionViewpoint {
    require constraint {
      doc /*
       * The view shall list each verification case in a table with its
       * identifier, case name, verified requirement, method, scenarios,
       * criteria, and status. Every row binds to a SysML verification case
       * usage whose objective verifies that requirement.
       */
    }
  }

  /*
   * Reusable view definitions are intentionally not added yet. A `view def`
   * should define a reusable view-construction recipe with filters, rendering,
   * or composition logic. The current AEBS pilot only needs concrete `view`
   * usages that expose feature-package content and render it for review.
   */
}
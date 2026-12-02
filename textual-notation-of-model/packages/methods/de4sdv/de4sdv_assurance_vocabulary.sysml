/*
 * DE4SDV assurance and evidence vocabulary kernel.
 *
 * Bounded assurance-argumentation item definitions and external-reference
 * vocabulary roles. Assurance claims, supporting arguments, and counter-claims
 * consume verification results and are not design-input requirements.
 */

package DE4SDV_AssuranceVocabulary {
  doc AssuranceClaimOntologyDefinition /* A claim about safety, security, compliance alignment, release readiness, or fitness-
   * for-use that requires argument and evidence before acceptance. Claims are bounded and
   * never imply certification or homologation. */
  comment about AssuranceClaimOntologyDefinition /* Bounded claim vocabulary only; no generic adequacy/acceptance
   * result is introduced. The assurance argumentation kinds below add no richer
   * claim/argument/counterclaim taxonomy. */


  doc EvidenceStatusOntologyDefinition /* Lifecycle status for evidence and verification results. DE4SDV does not define its own
   * status vocabulary: requirement verification status uses the upstream VVStatus enum, and
   * bounded evidence outcomes/dispositions use slice-local enums such as
   * MiddlewareEvidenceOutcome and MiddlewareEvidenceDisposition. */
  comment about EvidenceStatusOntologyDefinition /* The upstream VVStatus enum and slice-local bounded outcomes/dispositions remain
   * distinct authorities. No status copy, new enum, lifecycle-result collapse or policy
   * acceptance is introduced. */


  doc EvidenceArtifactOntologyDefinition /* A reviewable artifact that supports a verification, validation, assurance, or release
   * decision. */
  comment about EvidenceArtifactOntologyDefinition /* Artifact contents remain in evidence registers, retained files and typed references,
   * not in this documentation. Definition residence does not establish artifact
   * availability, maturity, adequacy or acceptance. */

  comment EvidenceArtifactVocabularyRole about EvidenceArtifactOntologyDefinition /* External
   * boundary: evidence-artifact content is external; the model has no authority
   * over it. The model owns only the typed reference role: the accepted
   * de4sdv.evidence-reference/v1 schema (case identity, artifact identity, exact
   * revision, digest, run, tested scope) and the model-resident reference
   * record RetainedExecutionRecordReference. No artifact bytes, status,
   * maturity, verdict or acceptance are mirrored, and no API element identity
   * is claimed for an artifact. */

  comment hasEvidenceVocabularyRole about EvidenceArtifactOntologyDefinition /* External boundary for hasEvidence
   * (VerificationCase to EvidenceArtifact): artifact association only, carried
   * by the case's typed de4sdv.evidence-reference/v1 record; content external, no
   * authority. The association exposes no verdict, pass, approval or acceptance
   * and implements no traversal: external data is required and an absent record
   * is never reported as an empty hop. It is not supportedByEvidence. */

  comment supportedByEvidenceVocabularyRole about AssuranceClaimOntologyDefinition /* The
   * supportedByEvidence relation (AssuranceClaim to EvidenceArtifact) records
   * one citation per cited artifact: the exact scoped claim (claim, subject,
   * configuration, conditions), the versioned evidence reference, the
   * rationale and the known limits. This is cited support, distinct from
   * hasEvidence artifact association. A claim is treated as established, or
   * acceptance is sought, only after a proportionate adequacy assessment of
   * the evidence set for the same exact scope and agreed criteria, which
   * reuses the cases, criteria, results, references and gaps it assesses.
   * That assessment is not a sufficiency verdict on each artifact: it keeps
   * its coverage, confidence and rigor bases, contrary results,
   * discrepancies, unresolved gaps, assessor and reasoning explicit; an
   * adequate set can establish a negative conclusion; and whether the set
   * supports the claim is the assessor's scoped conclusion, not checker
   * truth. The designated authority's scoped acceptance stays a separate
   * AcceptanceAttestationReference, with exceptions kept visible; neither
   * assessment nor acceptance turns exceptions or a generic Completed status
   * into unqualified satisfaction. Citation, adequacy and acceptance never
   * imply each other. Vocabulary only at this revision: no runtime traversal
   * is implemented here. */

  comment hasEvidenceStatusVocabularyRole about EvidenceStatusOntologyDefinition /* Successor
   * for the legacy hasEvidenceStatus (EvidenceArtifact to EvidenceStatus)
   * predicate. Scoped verification and validation activity status is the
   * unchanged adopted VVStatus, identified with the activity's subject,
   * configuration, comparison basis and result or evidence references;
   * EvidenceStatus resolves to that pinned VVStatus and to slice-local
   * bounded outcome/disposition enums. Each activity is exactly one
   * verification or one validation, applicable across needs, requirements,
   * designs, production outputs, system elements, integrated systems and
   * artifacts without inheriting requirement attributes; native need and
   * requirement verificationStatus attachments stay unchanged, and native
   * VerdictKind execution values stay distinct from the activity's status.
   * Completed includes the necessary result approval; CompletedUnsuccessful
   * could not complete; CompletedFailed completed with technical failure;
   * CompletedPassed completed successfully against the activity basis only,
   * not a broader scoped claim. No new universal status enum is introduced.
   * Artifact maturity, evidence-set adequacy and authority acceptance stay
   * separate, and Completed never means passed or accepted. Retirement:
   * hasEvidenceStatus takes no new model usage; consumers move to this
   * successor in a reviewed runtime change, which then retires the legacy
   * predicate (the authored ontology that declared it is removed). */

  /* Assurance argumentation kinds. A claim, its supporting arguments, and its
   * counter-claims are passive assurance records that consume verification
   * results. They are not design-input requirements: they do not derive from
   * stakeholder needs, carry no verification method, and are not verified by
   * verification cases. Each item definition carries an optional claimSubject
   * reference to the scoped subject or bench under assessment. */
  item def AssuranceClaim {
    doc /* A bounded statement about a subject, its configuration and conditions that requires argument and evidence before acceptance. It counts as established only after an adequacy assessment of the evidence set for the same exact scope; acceptance stays a separate authority record. A claim never implies certification or homologation. */
    ref part claimSubject[0..1];
  }

  item def AssuranceArgument {
    doc /* Cited support for a claim: the verification cases and retained evidence it relies on, with rationale and known limits. An argument establishes neither evidence adequacy nor acceptance. */
    ref part claimSubject[0..1];
  }

  item def AssuranceCounterClaim {
    doc /* A disclosed limit on the scope of a claim, tied to the gap record that keeps it open. It states what the claim must not be read to cover; it is not an obligation. */
    ref part claimSubject[0..1];
  }
}

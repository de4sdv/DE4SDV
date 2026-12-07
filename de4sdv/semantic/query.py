"""Agent-independent, revision-bound semantic query service.

This module is the reusable application layer exposed by CLI, MCP, or any other
client protocol. It contains no MCP- or Hermes-specific behavior. All engineering
relationships come from the ontology contract and :class:`SemanticTraversal`.

The four method-conformance surfaces of the frozen baseline Section 13
(``phase_contract``, ``increment_status``, ``method_gaps``,
``next_obligation``) evaluate one increment against the method gates read
from the bound model revision; every service over a revision binding has
them, with no separate method wiring. The three evaluation projections share
one canonical evaluation per increment (same evaluation key). A model without
gates answers ``CONTRACT_UNAVAILABLE``. ``increment_status``, ``method_gaps``
and ``next_obligation`` require the increment; ``phase_contract`` without one
lists the workflow the revision's charters declare.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from de4sdv.sysml_api.errors import ApiError, IdentityResolutionError, ServedModelMismatchError
from de4sdv.sysml_api.identity import IdentityResolution, resolve_identity
from de4sdv.sysml_api.qualified_names import QualifiedNameIndex
from de4sdv.sysml_api.repository import SysMLRepository, element_id, reference_ids
from de4sdv.sysml_api.revisions import RevisionBinding

from .api_binding import OntologyApiBinder
from .element_description import ElementDescriber, is_definition
from .increment_workflow import IncrementMethod, read_revision_method
from .impact import ImpactService
from .increment_evaluation import IncrementEvaluation, evaluate_increment, phase_contract_response
from .increment_scope import ModelView, parse_increment_id
from .kernel_contract import KernelContract
from .living_evaluation import (
    LIVING_PHASES,
    DomainEvaluation,
    PlemlCorpusContext,
    ProductEvaluation,
    build_pleml_corpus_context,
    evaluate_domain,
    evaluate_product,
    list_domains_status,
    list_products_status,
)
from .living_scope import discover_domains, discover_products, parse_domain_id, parse_product_id
from .method_evaluator import RevisionIdentity
from .revision_index import RevisionIndex
from .traversal import (
    EVIDENCE_CONTRACT_BLOCKED_REASON,
    SemanticTraversal,
    TraversalHop,
)


@dataclass
class SemanticQueryService:
    """Compact read-only semantic queries against one validated API revision."""

    repository: SysMLRepository
    binding: RevisionBinding
    contract: KernelContract
    binder: OntologyApiBinder
    traversal: SemanticTraversal
    impact_service: ImpactService
    expected_git_revision: str
    semantic_authority_id: str = ""
    #: Optional revision-matched PLEML receipts directory (never defaults to an unrelated local checkout).
    receipts_dir: Path | None = None
    _element_cache: list[dict[str, Any]] | None = field(
        default=None, init=False, repr=False
    )
    _impact_cache: dict[str, dict[str, Any]] = field(
        default_factory=dict, init=False, repr=False
    )
    _revision_methods: dict[tuple[str, str, str], IncrementMethod] = field(
        default_factory=dict, init=False, repr=False
    )
    _increment_evaluations: dict[tuple[str, str, str, str], IncrementEvaluation] = field(
        default_factory=dict, init=False, repr=False
    )
    _domain_evaluations: dict[tuple[str, str, str, str], DomainEvaluation] = field(
        default_factory=dict, init=False, repr=False
    )
    _product_evaluations: dict[tuple[str, str, str, str], ProductEvaluation] = field(
        default_factory=dict, init=False, repr=False
    )
    _pleml_contexts: dict[tuple[str, str, str], PlemlCorpusContext] = field(
        default_factory=dict, init=False, repr=False
    )
    _own_index: RevisionIndex | None = field(default=None, init=False, repr=False)
    #: (the served corpus, the view inputs its binding's export documents give), built once per corpus.
    _document_inputs: tuple[Any, dict[str, Any]] | None = field(default=None, init=False, repr=False)
    method_evaluation_count: int = field(default=0, init=False)

    def _revision(self) -> dict[str, Any]:
        return {
            "git_commit": self.binding.git_commit,
            "sysml_project_id": self.binding.sysml_project_id,
            "sysml_commit_id": self.binding.sysml_commit_id,
            "binding_status": self.binding.status(self.expected_git_revision),
            "scope": self.binding.scope,
            "semantic_authority": self.binding.semantic_authority.to_dict(),
        }

    def _provenance(self) -> list[dict[str, str]]:
        """Revision, model and semantic-authority provenance of an answer."""
        return [
            {
                "authority": "authoritative",
                "source": f"git://{self.binding.git_repository}/{self.binding.git_commit}",
            },
            {
                "authority": "authoritative",
                "source": (
                    f"sysml://{self.binding.sysml_project_id}/"
                    f"{self.binding.sysml_commit_id}"
                ),
            },
            {
                "authority": "semantic-authority",
                "source": f"semantic-authority://{self.binding.semantic_authority.id}",
            },
            {"authority": "derived", "source": "de4sdv.semantic.query"},
        ]

    def _require_valid_revision(self) -> None:
        self.binding.require_current(self.expected_git_revision)
        self.binding.require_semantic_authority(self.contract.identity)

    def _elements(self) -> list[dict[str, Any]]:
        self._require_valid_revision()
        if self._element_cache is None:
            self._element_cache = self.repository.list_elements(
                self.binding.sysml_project_id, self.binding.sysml_commit_id
            )
        return self._element_cache

    def _index(self, elements: list[dict[str, Any]]) -> RevisionIndex:
        """The corpus's revision index (the traversal's, shared with the method answers)."""
        shared = getattr(self.traversal, "revision_index", None)
        if callable(shared):
            return shared(elements)
        if self._own_index is None or self._own_index.elements is not elements:
            self._own_index = RevisionIndex(elements)
        return self._own_index

    def _qualified_names(self, elements: list[dict[str, Any]]) -> QualifiedNameIndex:
        """Qualified names computed from the corpus's ownership graph (built once per corpus)."""
        index = self._index(elements)
        return index.memo("qualified-names", lambda: QualifiedNameIndex(elements, by_id=index.by_id))

    def _resolve_in(
        self, identifier: str, elements: list[dict[str, Any]], *, expected_type: str | None = None
    ) -> IdentityResolution:
        try:
            return resolve_identity(identifier, elements, expected_type=expected_type,
                                    qualified_names=self._qualified_names(elements))
        except IdentityResolutionError as error:
            raise type(error)(
                f"{error} [searched revision: git {self.binding.git_commit}, SysML project "
                f"{self.binding.sysml_project_id} commit {self.binding.sysml_commit_id}]"
            ) from error

    def _resolve(
        self, identifier: str, *, expected_type: str | None = None
    ) -> tuple[IdentityResolution, list[dict[str, Any]]]:
        elements = self._elements()
        return self._resolve_in(identifier, elements, expected_type=expected_type), elements

    def _compact_element(self, element: dict[str, Any]) -> dict[str, Any]:
        candidate_id = element_id(element)
        if candidate_id is None:
            raise ValueError("semantic result element has no API UUID")
        return {
            "element_id": candidate_id,
            "sysml_type": str(element.get("@type") or ""),
            "declared_name": element.get("declaredName") or element.get("name"),
            "qualified_name": (
                element.get("qualifiedName")
                or self._qualified_names(self._elements()).qualified_name(candidate_id)
            ),
            "source_uri": (
                f"sysml://{self.binding.sysml_project_id}/"
                f"{self.binding.sysml_commit_id}/{candidate_id}"
            ),
        }

    def _edge(self, hop: TraversalHop) -> dict[str, Any]:
        source_id = element_id(hop.source)
        target_id = element_id(hop.target)
        api_object_id = element_id(hop.api_object)
        if source_id is None or target_id is None or api_object_id is None:
            raise ValueError("semantic traversal hop is missing an API UUID")
        return {
            "source": source_id,
            "predicate": hop.predicate,
            "target": target_id,
            "strategy": hop.strategy,
            "semantic_strength": hop.semantic_strength,
            "api_object_id": api_object_id,
            "api_object_type": str(hop.api_object.get("@type") or ""),
            **(
                {"witness": hop.witness}
                if getattr(hop, "witness", None)
                else {}
            ),
            "provenance": (
                f"sysml://{self.binding.sysml_project_id}/"
                f"{self.binding.sysml_commit_id}/{api_object_id}"
            ),
        }

    def _mapped_predicates(self) -> list[str]:
        """Return only ontology relationships with executable SysML mappings."""
        return sorted(
            name
            for name, value in self.contract.relationships.items()
            if isinstance(value, dict)
            and isinstance(value.get("sysml_mapping"), dict)
        )

    def model_status(self) -> dict[str, Any]:
        """Report whether this runtime can make an exact current-baseline claim."""
        status = self.binding.status(self.expected_git_revision)
        ontology_current = self.contract.identity == self.binding.semantic_authority
        current = (
            status == "synchronized"
            and self.binding.scope == "full-model"
            and ontology_current
        )
        reasons: list[str] = []
        if status != "synchronized":
            reasons.append(f"binding status is {status}")
        if self.binding.scope != "full-model":
            reasons.append(f"binding scope is {self.binding.scope}, not full-model")
        if not ontology_current:
            reasons.append(
                "semantic authority does not match the identity recorded in the binding"
            )
        gaps: list[dict[str, str]] = [
            {"category": "runtime-binding", "reason": reason} for reason in reasons
        ]
        element_count: int | None = None
        if current:
            try:
                elements = self._elements()
                element_count = len(elements)
            except ServedModelMismatchError as exc:
                current = False
                gaps.append({"category": "runtime-served-model", "reason": str(exc)})
            except ApiError as exc:
                current = False
                gaps.append(
                    {
                        "category": "runtime-api",
                        "reason": f"Bound SysML API revision is unavailable: {exc}",
                    }
                )
        payload: dict[str, Any] = {
            "query": "model_status",
            "current_baseline": current,
            "read_only": True,
            "revision": self._revision(),
            "element_count": element_count,
            "gaps": gaps,
            "provenance": self._provenance(),
            "semantic_authority": self._semantic_authority(),
        }
        return payload

    def _semantic_authority(self) -> dict[str, Any]:
        """Deployment provenance: which semantic authority produced answers.

        Always present. The model-authority service overrides it with the
        model-built ``sai-`` identity it serves; this base block only names
        the authority id it was constructed with (empty when none was given).
        """
        identifier = self.semantic_authority_id
        return {
            "id": identifier,
            "kind": identifier.split(":", 1)[0] if ":" in identifier else "unselected",
            "semantic_authority": self.binding.semantic_authority.id,
            "note": ("semantic authority id supplied at construction; production "
                     "surfaces construct the model-authority service"),
        }

    def resolve_element(
        self, identifier: str, *, expected_type: str | None = None
    ) -> dict[str, Any]:
        resolution, _ = self._resolve(identifier, expected_type=expected_type)
        return {
            "query": "resolve_element",
            "identifier": identifier,
            "resolution_level": resolution.level,
            "element": self._compact_element(resolution.element),
            "revision": self._revision(),
            "gaps": [],
            "provenance": self._provenance(),
        }

    def inspect_element(self, identifier: str) -> dict[str, Any]:
        """One element: identity, keyword, owning package and documentation; for a
        definition also its supertypes, owned and inherited features and enumerated values
        (:mod:`de4sdv.semantic.element_description`)."""
        resolution, elements = self._resolve(identifier)
        item = resolution.element
        index = self._index(elements)
        by_id = index.by_id
        describer = ElementDescriber(index, self._qualified_names(elements))
        item_id = element_id(item) or ""
        # Documentation an element references (API shape) and the documentation
        # it owns through a membership (the export's shape), each once.
        documentation: list[str] = []
        seen: set[str] = set()
        for document_id in reference_ids(item.get("documentation")):
            document = by_id.get(document_id, {})
            body = document.get("body") or document.get("bodyText")
            if body:
                documentation.append(str(body))
                seen.add(document_id)
        for document_id, body in describer.documentation(item_id):
            if document_id not in seen:
                documentation.append(body)
        references = sorted(
            {
                reference
                for key, value in item.items()
                if key not in {"@id", "elementId", "id"}
                for reference in reference_ids(value)
            }
        )
        compact = self._compact_element(item)
        compact.update(
            {
                "documentation": documentation,
                "referenced_element_ids": references,
                "keyword": describer.keyword(item_id),
                "owning_package": describer.owning_package(item_id),
            }
        )
        gaps: list[dict[str, str]] = (
            []
            if documentation
            else [
                {
                    "category": "documentation",
                    "reason": "No API-resident documentation is attached to the resolved element.",
                }
            ]
        )
        if is_definition(item):
            compact["definition"], definition_gaps = describer.definition(item_id)
            gaps.extend(definition_gaps)
        return {
            "query": "inspect_element",
            "identifier": identifier,
            "resolution_level": resolution.level,
            "element": compact,
            "revision": self._revision(),
            "gaps": gaps,
            "provenance": self._provenance(),
        }

    def _blocked_unsupported(self, predicate: str) -> dict[str, str]:
        """Structured unsupported record for one governed-blocked predicate.

        c5 integration closure (PR #249, R1): a predicate whose declared
        range is governed blocked cannot be evaluated, so its zero edges are
        NOT ordinary supported absence. The record shape is the reusable
        blocked/unsupported representation shared by the query surfaces.
        """
        return {
            "predicate": predicate,
            "authority_state": "blocked",
            "reason": EVIDENCE_CONTRACT_BLOCKED_REASON,
        }

    def semantic_neighbors(
        self, identifier: str, *, predicates: list[str] | None = None
    ) -> dict[str, Any]:
        resolution, elements = self._resolve(identifier)
        source = resolution.element
        selected = predicates or self._mapped_predicates()
        blocked_predicates = self.traversal.blocked_predicates()
        nodes: dict[str, dict[str, Any]] = {}
        edges: list[dict[str, Any]] = []
        gaps: list[dict[str, str]] = []
        unsupported: list[dict[str, str]] = []
        for predicate in selected:
            # Enforces ontology declaration and rejects unsupported names.
            self.contract.relationship_mapping(predicate)
            if predicate in blocked_predicates:
                # Blocked governed authority: zero edges by fail-closed
                # decision, reported as unsupported rather than ordinary
                # absence (c5 correction + integration closure, PR #249).
                unsupported.append(self._blocked_unsupported(predicate))
                continue
            recorded = list(getattr(self.traversal, "unsupported", None) or ())
            hops = self.traversal.traverse(predicate, source, elements)
            unsupported_now = [
                record for record in getattr(self.traversal, "unsupported", None) or ()
                if record not in recorded and record.get("predicate") == predicate
            ]
            if not hops and not unsupported_now:
                # An unsupported (incomplete/retired/blocked) evaluation is
                # reported as such by the traversal, never as ordinary absence.
                gaps.append(
                    {
                        "category": predicate,
                        "reason": (
                            "No ontology-mapped native relationship was found "
                            "from the resolved element in the bound API revision."
                        ),
                    }
                )
            for hop in hops:
                target_id = element_id(hop.target)
                if target_id is None:
                    raise ValueError("semantic neighbor has no API UUID")
                nodes[target_id] = self._compact_element(hop.target)
                edges.append(self._edge(hop))
        return {
            "query": "semantic_neighbors",
            "root": {
                **self._compact_element(source),
                "resolution_level": resolution.level,
            },
            "nodes": sorted(nodes.values(), key=lambda value: value["element_id"]),
            "edges": sorted(
                edges,
                key=lambda edge: (
                    edge["source"], edge["predicate"], edge["target"]
                ),
            ),
            "revision": self._revision(),
            # Mixed outcomes are allowed and expected: evaluated predicates
            # report ordinary gaps; blocked predicates appear here with the
            # reviewed missing-identity reason. ``semantic_status`` is
            # ``complete`` only when every requested predicate was evaluated.
            "semantic_status": (
                "incomplete" if unsupported else "complete"
            ),
            "unsupported_predicates": unsupported,
            "gaps": gaps,
            "provenance": self._provenance(),
        }

    def impact(self, identifier: str) -> dict[str, Any]:
        resolution, _ = self._resolve(identifier)
        root_id = element_id(resolution.element)
        if root_id is None:
            raise ValueError("impact root has no API UUID")
        if root_id not in self._impact_cache:
            self._impact_cache[root_id] = self.impact_service.impact(
                root_id, git_revision=self.expected_git_revision
            )
        return self._impact_cache[root_id]

    def trace(
        self, source_identifier: str, target_identifier: str, *, max_depth: int = 4
    ) -> dict[str, Any]:
        if max_depth < 1 or max_depth > 8:
            raise ValueError("max_depth must be between 1 and 8")
        source_resolution, elements = self._resolve(source_identifier)
        target_resolution = self._resolve_in(target_identifier, elements)
        source_id = element_id(source_resolution.element)
        target_id = element_id(target_resolution.element)
        if source_id is None or target_id is None:
            raise ValueError("trace endpoint has no API UUID")
        by_id = {
            candidate_id: item
            for item in elements
            if (candidate_id := element_id(item)) is not None
        }
        predicates = self._mapped_predicates()
        blocked_predicates = self.traversal.blocked_predicates()
        unavailable = [self._blocked_unsupported(p) for p in sorted(blocked_predicates)]
        frontier: list[tuple[str, list[dict[str, Any]]]] = [(source_id, [])]
        visited = {source_id}
        path: list[dict[str, Any]] | None = None
        while frontier:
            current_id, current_path = frontier.pop(0)
            if len(current_path) >= max_depth:
                continue
            current = by_id[current_id]
            for predicate in predicates:
                if predicate in blocked_predicates:
                    # Blocked governed authority: this predicate was not
                    # available during traversal (c5 correction, PR #249).
                    # Record it; never attribute a failed trace to it.
                    continue
                for hop in self.traversal.traverse(predicate, current, elements):
                    edge = self._edge(hop)
                    next_id = edge["target"]
                    candidate_path = [*current_path, edge]
                    if next_id == target_id:
                        path = candidate_path
                        frontier = []
                        break
                    if next_id not in visited:
                        visited.add(next_id)
                        frontier.append((next_id, candidate_path))
                if path is not None:
                    break
            if path is not None:
                break
        # ``unavailable_predicates`` distinguishes "no supported path was
        # found" from "all relevant semantic paths were fully evaluated and
        # proven absent": when blocked predicates could not participate, the
        # latter claim cannot be made (c5 integration closure, PR #249).
        unavailable_block = [
            {
                "category": "semantic-trace-unavailable",
                "reason": (
                    "Ontology-mapped predicate "
                    f"{record['predicate']} was unavailable during this "
                    "trace: " + record["reason"]
                ),
            }
            for record in unavailable
        ]
        if path is None:
            return {
                "query": "trace",
                "source": self._compact_element(source_resolution.element),
                "target": self._compact_element(target_resolution.element),
                "path": [],
                "revision": self._revision(),
                "semantic_status": (
                    "incomplete" if unavailable else "complete"
                ),
                "unsupported_predicates": unavailable,
                "gaps": [
                    {
                        "category": "semantic-trace",
                        "reason": (
                            "No path using ontology-declared semantic mappings was "
                            f"found within depth {max_depth}."
                        ),
                    }
                ]
                + unavailable_block,
                "provenance": self._provenance(),
            }
        return {
            "query": "trace",
            "source": self._compact_element(source_resolution.element),
            "target": self._compact_element(target_resolution.element),
            "path": path,
            "revision": self._revision(),
            "semantic_status": (
                "incomplete" if unavailable else "complete"
            ),
            "unsupported_predicates": unavailable,
            "gaps": [],
            "provenance": self._provenance(),
        }

    def verification_coverage(self, requirement_identifier: str) -> dict[str, Any]:
        report = self.impact(requirement_identifier)
        verification_ids = {
            edge["target"]
            for edge in report["edges"]
            if edge["predicate"] == "verifiedBy"
        }
        verified_evidence_ids = {
            edge["source"]
            for edge in report["edges"]
            if edge["predicate"] == "verifiedBy"
        }
        evidence_ids = {
            edge["target"]
            for edge in report["edges"]
            if edge["predicate"] == "hasRelevantEvidenceContract"
        }
        nodes_by_id = {node["element_id"]: node for node in report["nodes"]}
        verification_gaps = [
            gap for gap in report["gaps"] if gap["category"] == "verification"
        ]
        # c5 integration closure (PR #249, R1; corrected): the blocked
        # EvidenceContract range is a distinct state from evaluated absence.
        # Detection reads the STRUCTURED governed authority state from the
        # traversal's blocked-predicate source — never human-readable gap
        # prose: structured authority state -> coverage unsupported state.
        # While the range is blocked the impact evidence gap is always
        # present (the fail-closed gate emits nothing), and when the range is
        # ever unblocked this check self-corrects to False. Coverage must
        # never be reported as ordinary "uncovered" solely because no
        # EvidenceContract edges were emitted, and the missing-identity
        # reason must survive into this result.
        blocked = "hasRelevantEvidenceContract" in self.traversal.blocked_predicates()
        unsupported: list[dict[str, str]] = []
        if blocked:
            unsupported.append(self._blocked_unsupported("hasRelevantEvidenceContract"))
            verification_gaps.append(
                {
                    "category": "verification-unsupported",
                    "reason": (
                        "Verification coverage through the declared "
                        "hasRelevantEvidenceContract range cannot be assessed: "
                        + EVIDENCE_CONTRACT_BLOCKED_REASON
                    ),
                }
            )
        unverified_evidence_ids = evidence_ids - verified_evidence_ids
        if unverified_evidence_ids and verification_ids:
            status = "partial"
            verification_gaps.append(
                {
                    "category": "verification",
                    "reason": (
                        "No native verification relationship covers evidence "
                        "contracts: " + ", ".join(sorted(unverified_evidence_ids))
                    ),
                }
            )
        elif verification_ids and not verification_gaps:
            status = "covered"
        elif verification_ids:
            status = "partial"
        elif blocked:
            # The EvidenceContract range is blocked: coverage through it is
            # not assessable, which is a different state from an evaluated
            # absence of verification cases.
            status = "incomplete"
        else:
            status = "uncovered"
        return {
            "query": "verification_coverage",
            "requirement": report["root"],
            "status": status,
            "semantic_status": (
                "incomplete" if unsupported else "complete"
            ),
            "unsupported_predicates": unsupported,
            "evidence_contracts": [
                nodes_by_id[candidate]
                for candidate in sorted(evidence_ids)
                if candidate in nodes_by_id
            ],
            "verification_cases": [
                nodes_by_id[candidate]
                for candidate in sorted(verification_ids)
                if candidate in nodes_by_id
            ],
            "unverified_evidence_contracts": [
                nodes_by_id[candidate]
                for candidate in sorted(unverified_evidence_ids)
                if candidate in nodes_by_id
            ],
            "verification_edges": [
                edge for edge in report["edges"] if edge["predicate"] == "verifiedBy"
            ],
            "revision": report["revision"],
            "gaps": verification_gaps,
            "provenance": report["provenance"],
        }

    # ------------------------------------------------------------------
    # Method-conformance surfaces (frozen baseline Section 13)
    # ------------------------------------------------------------------

    def _revision_identity(self) -> RevisionIdentity:
        return RevisionIdentity(
            git_commit=self.binding.git_commit,
            sysml_project_id=self.binding.sysml_project_id,
            sysml_commit_id=self.binding.sysml_commit_id,
            scope=self.binding.scope,
        )

    def _export_document_inputs(self, elements: list[dict[str, Any]]) -> dict[str, Any]:
        """The view inputs that the binding's export documents give, built once per served corpus: the
        export's source documents, its external references, and the library pins bound from them, as the
        export loader builds them (``export_document_inputs``). They come from the ingestion record in the
        revision binding, never from files at this checkout. Empty when the binding records no export
        documents or records another corpus's: the checks that need them then stay method side."""
        cached = self._document_inputs
        if cached is not None and cached[0] is elements:
            return cached[1]
        documents = getattr(self.binding, "export_documents", None)
        inputs: dict[str, Any] = {}
        if documents is not None and documents.problem_for(elements) is None:
            from .export_evaluation import export_document_inputs

            inputs = export_document_inputs(elements, documents.element_sources, documents.external_references)
        self._document_inputs = (elements, inputs)
        return inputs

    def _method_view(self) -> ModelView:
        # _elements() enforces the revision gates (exact Git SHA, semantic
        # authority) before any method answer is produced.
        if self.binding is None or self.repository is None or self.traversal is None:
            raise RuntimeError(
                "no revision binding is configured for this runtime; method gates are "
                "read from the bound model revision"
            )
        elements = self._elements()
        return ModelView(elements, self.traversal, **self._export_document_inputs(elements))

    def _revision_key(self) -> tuple[str, str, str]:
        return (
            self.binding.git_commit,
            self.binding.sysml_project_id,
            self.binding.sysml_commit_id,
        )

    def revision_method(self) -> IncrementMethod:
        """The workflow the bound revision's charters declare, when there is exactly one (read once)."""
        view = self._method_view()
        key = self._revision_key()
        if key not in self._revision_methods:
            self._revision_methods[key] = read_revision_method(
                view, revision_label=self.binding.git_commit
            )
        return self._revision_methods[key]

    def increment_evaluation(self, increment: str) -> IncrementEvaluation:
        """The canonical method evaluation of one increment (computed once).

        The method is the workflow the increment's own charter declares.
        """
        identifier = parse_increment_id(increment)
        view = self._method_view()  # revision gates before any method answer
        key = (*self._revision_key(), identifier)
        if key not in self._increment_evaluations:
            self.method_evaluation_count += 1
            self._increment_evaluations[key] = evaluate_increment(
                view, identifier, revision=self._revision_identity()
            )
        return self._increment_evaluations[key]

    def domain_evaluation(self, domain: str) -> DomainEvaluation:
        """The canonical continuous evaluation of one living shared-asset domain (computed once)."""
        identifier = parse_domain_id(domain)
        view = self._method_view()
        key = (*self._revision_key(), identifier)
        if key not in self._domain_evaluations:
            self.method_evaluation_count += 1
            self._domain_evaluations[key] = evaluate_domain(
                view, identifier, revision=self._revision_identity()
            )
        return self._domain_evaluations[key]

    def _pleml_context(self) -> PlemlCorpusContext:
        view = self._method_view()
        key = self._revision_key()
        if key not in self._pleml_contexts:
            self._pleml_contexts[key] = build_pleml_corpus_context(view, receipts_dir=self.receipts_dir)
        return self._pleml_contexts[key]

    def product_evaluation(self, product: str) -> ProductEvaluation:
        """The canonical continuous evaluation of one configured product model (computed once)."""
        identifier = parse_product_id(product)
        view = self._method_view()
        key = (*self._revision_key(), identifier)
        if key not in self._product_evaluations:
            self.method_evaluation_count += 1
            self._product_evaluations[key] = evaluate_product(
                view,
                identifier,
                revision=self._revision_identity(),
                receipts_dir=self.receipts_dir,
                corpus_context=self._pleml_context(),
            )
        return self._product_evaluations[key]

    @staticmethod
    def _select_scope_target(
        *, increment: str | None, domain: str | None, product: str | None
    ) -> tuple[str, str]:
        provided = [
            (kind, val)
            for kind, val in (("increment", increment), ("domain", domain), ("product", product))
            if val is not None
        ]
        if len(provided) != 1:
            raise ValueError("provide exactly one of increment, domain, or product")
        return provided[0]

    def _with_provenance(self, response: dict[str, Any]) -> dict[str, Any]:
        response["service_provenance"] = self._provenance()
        return response

    def phase_contract(self, phase: str | None = None, *, increment: str | None = None) -> dict[str, Any]:
        """Candidate-independent read of the method checks (never a verdict).

        With an increment: the workflow its charter declares, each check with
        that increment's applicability. Without one: the workflow the
        revision's charters declare, when they declare exactly one.
        """
        if increment is not None:
            return self._with_provenance(self.increment_evaluation(increment).phase_contract(phase))
        view = self._method_view()
        return self._with_provenance(
            phase_contract_response(self.revision_method(), view, self._revision_identity(), phase=phase)
        )

    def domain_status(self, phase: str | None = None, *, domain: str | None = None) -> dict[str, Any]:
        """Per-phase readiness, assumptions, open gaps, and verification coverage of living shared-asset domains."""
        if phase is not None and phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        if domain is None:
            if phase is not None:
                raise ValueError("phase filtering requires specifying a domain identifier")
            view = self._method_view()
            evals = [self.domain_evaluation(dom.domain_id) for dom in discover_domains(view)]
            return self._with_provenance(
                list_domains_status(view, revision=self._revision_identity(), evaluations=evals)
            )
        return self._with_provenance(self.domain_evaluation(domain).status(phase))

    def product_status(self, *, product: str | None = None) -> dict[str, Any]:
        """Configuration validity, portfolio admission, PLEML binding checks, and readiness of product models."""
        if product is None:
            view = self._method_view()
            evals = [self.product_evaluation(prod.product_id) for prod in discover_products(view)]
            return self._with_provenance(
                list_products_status(
                    view,
                    revision=self._revision_identity(),
                    receipts_dir=self.receipts_dir,
                    evaluations=evals,
                )
            )
        return self._with_provenance(self.product_evaluation(product).status())

    def increment_status(self, phase: str | None = None, *, increment: str) -> dict[str, Any]:
        """Per-phase status of one legacy transition increment against the model's method checks."""
        return self._with_provenance(self.increment_evaluation(increment).status(phase))

    def method_gaps(
        self,
        phase: str | None = None,
        *,
        increment: str | None = None,
        domain: str | None = None,
        product: str | None = None,
    ) -> dict[str, Any]:
        """Unmet blocking checks and advisory notes of one living domain, product model, or legacy increment."""
        kind, target = self._select_scope_target(increment=increment, domain=domain, product=product)
        if kind == "domain":
            return self._with_provenance(self.domain_evaluation(target).gaps(phase))
        if kind == "product":
            if phase is not None:
                raise ValueError("phase filtering does not apply to product-model queries")
            return self._with_provenance(self.product_evaluation(target).gaps())
        return self._with_provenance(self.increment_evaluation(target).gaps(phase))

    def next_obligation(
        self,
        phase: str | None = None,
        *,
        increment: str | None = None,
        domain: str | None = None,
        product: str | None = None,
    ) -> dict[str, Any]:
        """The first actionable check of one living domain, product model, or legacy increment."""
        kind, target = self._select_scope_target(increment=increment, domain=domain, product=product)
        if kind == "domain":
            return self._with_provenance(self.domain_evaluation(target).next_obligation(phase))
        if kind == "product":
            if phase is not None:
                raise ValueError("phase filtering does not apply to product-model queries")
            return self._with_provenance(self.product_evaluation(target).next_obligation())
        return self._with_provenance(self.increment_evaluation(target).next_obligation(phase))

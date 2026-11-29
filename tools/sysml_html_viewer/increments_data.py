"""The Increments dashboard projection, derived from the SysML v2 API corpus.

The **Increments** page on ``viewer.de4sdv.org`` carries no model copy:
discovered engineering increments, per-phase method verdicts, phase-exit
readiness, blocking and advisory method checks, next actionable obligations,
model-resident ``Gap`` usages, and ``IncrementBaselineDecision`` /
``IncrementLifecycleDecision`` records are projected here from the deployed
SysML v2 API corpus through the repository's semantic engine.

Fail closed: a binding without a served model or export documents, a corpus
that mismatches either record, a runtime without semantic traversal, or a
missing kernel binding for ``EngineeringIncrement`` /
``IncrementTraceObligations`` refuses the projection with
:class:`IncrementsProjectionError`. There is no partial or guessed catalogue.

Results describe model content only; no acceptance, compliance, certification,
or evidence-adequacy claim follows from them.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from de4sdv.semantic.export_evaluation import export_document_inputs
from de4sdv.semantic.increment_discovery import declared_increments
from de4sdv.semantic.increment_evaluation import CLAIM_BOUNDARY, evaluate_increment
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.increment_workflow import PHASE_ORDER
from de4sdv.semantic.method_evaluator import RevisionIdentity
from de4sdv.sysml_api.errors import IdentityNotFoundError

from .feature_configurator_data import _documentation

SCHEMA = "de4sdv.viewer-increments/v1"
#: Viewer-rendered source roots (``generate.DEFAULT_ROOTS``); only paths under
#: these prefixes link to ``pages/<path>.html`` in the generated viewer.
_VIEWER_SOURCE_ROOTS = (
    "textual-notation-of-model/packages/",
    "model-based-product-line-engineering/feature-models/",
    "model-based-product-line-engineering/feature-configurations/",
)
#: Optional kernel classes used for model-resident enrichments (ADR 0011).
_GAP_CLASS = "Gap"
_BASELINE_DECISION_CLASS = "IncrementBaselineDecision"
_LIFECYCLE_DECISION_CLASS = "IncrementLifecycleDecision"


class IncrementsProjectionError(ValueError):
    """The API revision cannot back the Increments projection."""


def _viewer_href(source: str | None) -> str | None:
    if not source or not source.endswith(".sysml"):
        return None
    if source.startswith(_VIEWER_SOURCE_ROOTS) and "/fixtures/" not in source:
        return f"pages/{source}.html"
    return None


def _source_fields(
    element_sources: Mapping[str, str],
    element_id: str | None,
) -> dict[str, str | None]:
    source = element_sources.get(str(element_id or "")) if element_id else None
    return {"source": source, "viewer_href": _viewer_href(source)}


def _feature_value_labels(view: ModelView, element_id: str, feature_name: str) -> list[str]:
    by_id = view.index.by_id
    values: list[str] = []
    for leaf in view.index.feature_values(element_id, feature_name):
        raw = leaf.value
        if raw is None:
            continue
        if leaf.kind == "reference":
            target = by_id.get(str(raw)) or {}
            label = (
                target.get("declaredShortName")
                or target.get("declaredName")
                or target.get("name")
                or str(raw)
            )
            values.append(str(label))
        else:
            values.append(str(raw))
    return values


def _safe_lineage_members(
    view: ModelView,
    element_ids: Iterable[str],
    ontology_class: str,
    notes: list[str],
    warned_classes: set[str],
) -> list[str]:
    """Return PartUsage IDs in ``element_ids`` conforming to ``ontology_class``.

    Uses validated kernel identity (ADR 0011) only; if a revision binding omits
    an optional enrichment class, records a transparent note once instead of
    falling back to name matching.
    """
    by_id = view.index.by_id
    matched: list[str] = []
    for eid in element_ids:
        el = by_id.get(eid)
        if not isinstance(el, Mapping) or el.get("@type") != "PartUsage":
            continue
        try:
            in_cls = view.in_lineage(eid, ontology_class)
        except IdentityNotFoundError:
            if ontology_class not in warned_classes:
                warned_classes.add(ontology_class)
                notes.append(
                    f"revision binding carries no validated kernel binding for "
                    f"'{ontology_class}'; that enrichment is omitted"
                )
            return []
        if in_cls:
            matched.append(eid)
    return sorted(
        matched,
        key=lambda eid: (
            str((by_id.get(eid) or {}).get("declaredShortName") or "~"),
            view.index.qualified_name(eid),
            eid,
        ),
    )


def _describe_model_item(
    view: ModelView,
    by_id: Mapping[str, Mapping[str, Any]],
    element_sources: Mapping[str, str],
    element_id: str,
    *,
    include_disposition: bool = False,
) -> dict[str, Any]:
    el = by_id.get(element_id) or {}
    record: dict[str, Any] = {
        "element_id": element_id,
        "short_name": el.get("declaredShortName") or None,
        "name": el.get("declaredName") or el.get("name") or element_id,
        "qualified_name": view.index.qualified_name(element_id),
        "doc": _documentation(by_id, element_id),
        **_source_fields(element_sources, element_id),
    }
    if include_disposition:
        dispositions = _feature_value_labels(view, element_id, "disposition")
        record["disposition"] = ", ".join(dispositions) if dispositions else None
    return record


def _compact_method_gap(
    item: Mapping[str, Any],
    element_sources: Mapping[str, str],
) -> dict[str, Any]:
    subjects: list[dict[str, Any]] = []
    diagnostics: list[str] = [
        str(d) for d in item.get("diagnostics") or [] if isinstance(d, str) and d.strip()
    ]
    for raw_subject in item.get("subjects") or []:
        if not isinstance(raw_subject, Mapping):
            continue
        for diag in raw_subject.get("diagnostics") or []:
            if isinstance(diag, str) and diag.strip() and diag not in diagnostics:
                diagnostics.append(diag)
        sid = raw_subject.get("element_id")
        name = raw_subject.get("name")
        short_name = raw_subject.get("short_name")
        if not (sid or name or short_name):
            continue
        subjects.append({
            "element_id": sid,
            "short_name": short_name,
            "name": name,
            "qualified_name": raw_subject.get("qualified_name"),
            **_source_fields(element_sources, str(sid or "")),
        })
    subject = item.get("subject")
    if isinstance(subject, Mapping) and not subjects:
        sid = subject.get("element_id")
        name = subject.get("name")
        short_name = subject.get("short_name")
        if sid or name or short_name:
            subjects.append({
                "element_id": sid,
                "short_name": short_name,
                "name": name,
                "qualified_name": subject.get("qualified_name"),
                **_source_fields(element_sources, str(sid or "")),
            })
    return {
        "gate": item.get("gate"),
        "phase": item.get("phase") or item.get("stage"),
        "predicate": item.get("predicate"),
        "required": bool(item.get("required", False)),
        "kind": item.get("kind"),
        "conformance_verdict": item.get("conformance_verdict"),
        "evaluation_state": item.get("evaluation_state"),
        "assessment_coverage": item.get("assessment_coverage"),
        "reason_codes": list(item.get("reason_codes") or []),
        "claim_boundary": item.get("claim_boundary"),
        "what_to_author": item.get("what_to_author") or item.get("what_satisfies"),
        "diagnostics": diagnostics,
        "subjects": subjects,
    }


def _compact_next(next_payload: Mapping[str, Any]) -> dict[str, Any]:
    gate = next_payload.get("next")
    compact_gate = None
    if isinstance(gate, Mapping):
        compact_gate = {
            "obligation_id": gate.get("obligation_id") or gate.get("gate"),
            "phase": gate.get("stage") or gate.get("phase"),
            "predicate": gate.get("predicate"),
            "kind": gate.get("kind"),
            "reason_codes": list(gate.get("reason_codes") or []),
            "what_to_author": gate.get("what_to_author") or gate.get("what_satisfies"),
        }
    return {
        "gate": compact_gate,
        "reason": next_payload.get("reason"),
        "vacuous_phases": list(next_payload.get("vacuous_phases") or []),
    }


def _phase_sort_key(phase: str) -> tuple[int, str]:
    return (PHASE_ORDER.get(phase, len(PHASE_ORDER)), phase)


def build_projection(service: Any, elements: list[dict[str, Any]]) -> dict[str, Any]:
    """Project the Increments dashboard data from the deployment's API corpus."""
    binding = getattr(service, "binding", None)
    served = getattr(binding, "served_model", None) if binding is not None else None
    documents = getattr(binding, "export_documents", None) if binding is not None else None
    traversal = getattr(service, "traversal", None)
    if binding is None or served is None:
        raise IncrementsProjectionError("the deployment binding records no served model")
    if documents is None:
        raise IncrementsProjectionError(
            "the deployment binding records no export documents; "
            "increments cannot be traced to their source documents"
        )
    if traversal is None:
        raise IncrementsProjectionError(
            "the semantic runtime carries no traversal engine"
        )

    doc_problem = documents.problem_for(elements)
    if doc_problem is not None:
        raise IncrementsProjectionError(doc_problem)

    element_sources = dict(documents.element_sources)
    doc_inputs = export_document_inputs(
        elements, element_sources, list(documents.external_references)
    )
    view = ModelView(elements, traversal, **doc_inputs)
    try:
        discovery = declared_increments(view)
    except IdentityNotFoundError as exc:
        raise IncrementsProjectionError(
            f"the revision binding cannot discover increments: {exc}"
        ) from exc

    revision = RevisionIdentity(
        git_commit=str(binding.git_commit),
        sysml_project_id=str(binding.sysml_project_id),
        sysml_commit_id=str(binding.sysml_commit_id),
        scope=str(getattr(binding, "scope", "full-model")),
    )
    by_id = view.index.by_id
    notes = list(discovery.notes)
    warned_classes: set[str] = set()

    workflow_phases_seen: set[str] = set()
    increments_out: list[dict[str, Any]] = []

    pass_count = 0
    fail_count = 0
    other_count = 0
    total_blocking_checks = 0
    total_advisory_checks = 0
    total_model_gaps = 0
    baselined_count = 0

    for declared in discovery.increments:
        evaluation = evaluate_increment(
            view, declared.increment_id, revision=revision
        )
        status = evaluation.status()
        gaps = evaluation.gaps()
        next_ob = evaluation.next_obligation()

        inc_block = status.get("increment") or {}
        usage = dict(inc_block.get("usage") or declared.usage)
        usage_id = str(usage.get("element_id") or "")
        usage["doc"] = _documentation(by_id, usage_id)
        usage.update(_source_fields(element_sources, usage_id))

        charter = inc_block.get("charter")
        if isinstance(charter, Mapping):
            charter = dict(charter)
            cid = str(charter.get("element_id") or "")
            charter["doc"] = _documentation(by_id, cid)
            charter.update(_source_fields(element_sources, cid))

        package = inc_block.get("package")
        if isinstance(package, Mapping):
            package = dict(package)
            pid = str(package.get("element_id") or "")
            package.update(_source_fields(element_sources, pid))

        scope_packages: list[dict[str, Any]] = []
        for pkg_id in evaluation.scope.scope_packages:
            scope_packages.append({
                "element_id": pkg_id,
                "name": view.label(pkg_id),
                "qualified_name": view.index.qualified_name(pkg_id),
                **_source_fields(element_sources, pkg_id),
            })

        blocking_list = [
            _compact_method_gap(item, element_sources)
            for item in gaps.get("blocking") or []
            if isinstance(item, Mapping)
        ]
        advisory_list = [
            _compact_method_gap(item, element_sources)
            for item in gaps.get("advisory") or []
            if isinstance(item, Mapping)
        ]
        blocking_by_phase: dict[str, int] = {}
        for item in blocking_list:
            p = str(item.get("phase") or "")
            blocking_by_phase[p] = blocking_by_phase.get(p, 0) + 1
        advisory_by_phase: dict[str, int] = {}
        for item in advisory_list:
            p = str(item.get("phase") or "")
            advisory_by_phase[p] = advisory_by_phase.get(p, 0) + 1

        phases_out: list[dict[str, Any]] = []
        for phase_entry in status.get("phases") or []:
            if not isinstance(phase_entry, Mapping):
                continue
            pname = str(phase_entry.get("phase") or "")
            if pname:
                workflow_phases_seen.add(pname)
            gates_map = phase_entry.get("gates")
            phases_out.append({
                "phase": pname,
                "applicability": phase_entry.get("applicability"),
                "coverage": phase_entry.get("coverage"),
                "executable_checks": int(phase_entry.get("executable_checks") or 0),
                "assessment_coverage": phase_entry.get("assessment_coverage"),
                "evaluation_state": phase_entry.get("evaluation_state"),
                "conformance_verdict": phase_entry.get("conformance_verdict"),
                "phase_exit": phase_entry.get("phase_exit"),
                "gates": dict(gates_map) if isinstance(gates_map, Mapping) else {},
                "blocking_count": blocking_by_phase.get(pname, 0),
                "advisory_count": advisory_by_phase.get(pname, 0),
            })

        scope_ids = list(evaluation.scope.scope_elements)
        model_gap_ids = _safe_lineage_members(
            view, scope_ids, _GAP_CLASS, notes, warned_classes
        )
        baseline_ids = _safe_lineage_members(
            view, scope_ids, _BASELINE_DECISION_CLASS, notes, warned_classes
        )
        lifecycle_ids = _safe_lineage_members(
            view, scope_ids, _LIFECYCLE_DECISION_CLASS, notes, warned_classes
        )
        baseline_id_set = set(baseline_ids)

        model_gaps = [
            _describe_model_item(view, by_id, element_sources, gid)
            for gid in model_gap_ids
        ]
        baseline_decisions = [
            _describe_model_item(
                view, by_id, element_sources, bid, include_disposition=True
            )
            for bid in baseline_ids
        ]
        lifecycle_decisions = [
            {
                **_describe_model_item(
                    view, by_id, element_sources, lid, include_disposition=True
                ),
                "is_baseline_decision": lid in baseline_id_set,
            }
            for lid in lifecycle_ids
        ]

        verdict = status.get("conformance_verdict")
        if verdict == "PASS":
            pass_count += 1
        elif verdict == "FAIL":
            fail_count += 1
        else:
            other_count += 1
        total_blocking_checks += len(blocking_list)
        total_advisory_checks += len(advisory_list)
        total_model_gaps += len(model_gaps)
        if baseline_decisions:
            baselined_count += 1

        increments_out.append({
            "id": declared.increment_id,
            "resolution": inc_block.get("resolution"),
            "evaluation_key": evaluation.evaluation_key,
            "executable_contract_available": bool(
                status.get("executable_contract_available", False)
            ),
            "assessment_coverage": status.get("assessment_coverage"),
            "evaluation_state": status.get("evaluation_state"),
            "conformance_verdict": verdict,
            "usage": usage,
            "charter": charter,
            "package": package,
            "declared_phases": list(inc_block.get("declared_phases") or []),
            "coverage": status.get("coverage"),
            "scope": {
                "packages": scope_packages,
                "elements": len(scope_ids),
            },
            "phases": phases_out,
            "method_gaps": {
                "blocking": blocking_list,
                "advisory": advisory_list,
            },
            "next_obligation": _compact_next(next_ob),
            "model_gaps": model_gaps,
            "baseline_decisions": baseline_decisions,
            "lifecycle_decisions": lifecycle_decisions,
        })

    not_evaluated_out: list[dict[str, Any]] = []
    for item in discovery.not_evaluated:
        uid = str(item.usage.get("element_id") or "")
        not_evaluated_out.append({
            "usage": {
                **dict(item.usage),
                **_source_fields(element_sources, uid),
            },
            "charters": [
                {
                    **dict(c),
                    **_source_fields(element_sources, str(c.get("element_id") or "")),
                }
                for c in item.charters
            ],
            "reason": item.reason,
        })

    ordered_phases = sorted(
        workflow_phases_seen or set(PHASE_ORDER.keys()),
        key=_phase_sort_key,
    )
    startup = getattr(service, "startup", None)
    return {
        "schema": SCHEMA,
        "claim_boundary": CLAIM_BOUNDARY,
        "source": {
            "kind": "sysml-v2-api",
            "git_commit": binding.git_commit,
            "sysml_project_id": binding.sysml_project_id,
            "sysml_commit_id": binding.sysml_commit_id,
            "semantic_authority": binding.semantic_authority.id,
            "semantic_validation": getattr(binding, "semantic_validation", None),
            "served_model": served.content_sha256,
            "served_element_count": served.element_count,
            "export_documents": documents.content_sha256,
            "binding_sha256": getattr(startup, "binding_sha256", None),
            "element_count": len(elements),
        },
        "summary": {
            "increment_count": len(increments_out),
            "pass_count": pass_count,
            "fail_count": fail_count,
            "other_count": other_count,
            "not_evaluated_count": len(not_evaluated_out),
            "total_blocking_checks": total_blocking_checks,
            "total_advisory_checks": total_advisory_checks,
            "total_model_gaps": total_model_gaps,
            "baselined_count": baselined_count,
        },
        "workflow_phases": ordered_phases,
        "increments": increments_out,
        "not_evaluated": not_evaluated_out,
        "notes": notes,
    }

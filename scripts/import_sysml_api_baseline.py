#!/usr/bin/env python3
"""Import and semantically validate an official full-model SysML JSON export."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from de4sdv.semantic.corpus_cache import write_binding_corpus_snapshot
from de4sdv.semantic.kernel_contract import KernelContract
from de4sdv.semantic.trace_vocabulary_traversal import targetless_check
from de4sdv.semantic.validation import cross_check_model_provider, validate_ontology_bindings
from de4sdv.sysml_api.baseline import BaselineExportBundle, BaselineManifest
from de4sdv.sysml_api.client import ApiClient
from de4sdv.sysml_api.export_documents import ExportDocuments
from de4sdv.sysml_api.ingestion import import_baseline
from de4sdv.sysml_api.repository import SysMLRepository
from de4sdv.sysml_api.revisions import KernelElementBinding, RevisionBinding
from de4sdv.sysml_api.served_model import ServedModel

# The baseline goes to the API as ONE commit request, and the API answers only
# once every element is persisted. urllib's timeout bounds the silence between
# bytes, so this value is the longest commit the importer tolerates — not a
# total budget. On 2026-11-07 the production API needed more than the former
# 600 s for 122,423 elements (it finished; the client had already refused and
# the release was lost). A fresh database on the CI runner stays well under
# that; production carries every previous release and gets slower per release.
DEFAULT_API_TIMEOUT_SECONDS = 3600.0


def _git_head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_import(
    *,
    api_url: str,
    export_path: Path,
    binding_path: Path,
    report_path: Path,
    project_name: str | None,
    git_repository: str,
    api_host_header: str | None = None,
    candidate: bool = False,
    api_timeout_seconds: float = DEFAULT_API_TIMEOUT_SECONDS,
    corpus_snapshot_dir: Path | None = None,
    corpus_snapshot_endpoint_url: str | None = None,
) -> dict[str, object]:
    head = _git_head()
    bundle = BaselineExportBundle.load(export_path)
    if bundle.git_commit != head:
        raise RuntimeError(
            f"baseline export is stale: artifact={bundle.git_commit}, checked-out HEAD={head}"
        )
    bundle.require_current_sources(BaselineManifest.discover(ROOT))
    # default_headers is an injection point, not a bypass: callers on the
    # deployment host reach the API container directly (Caddy's Host rewrite
    # is out of the path there), and the API's AllowedHostsFilter rejects a
    # raw bridge-IP Host header with 400. Public exposure is unchanged.
    default_headers = {"Host": api_host_header} if api_host_header else {}
    client = ApiClient(api_url, timeout=api_timeout_seconds, default_headers=default_headers)
    default_name = (
        f"DE4SDV candidate {head[:12]} {datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        if candidate
        else f"DE4SDV full baseline {head[:12]}"
    )
    imported = import_baseline(
        client,
        bundle,
        project_name=project_name or default_name,
    )
    # Reuse the exact API element objects read back and verified inside
    # import_baseline() for this immutable commit rather than fetching the
    # entire commit over HTTP a second time. Never falls back to export values.
    if imported.readback_elements is not None:
        elements = list(imported.readback_elements)
    else:
        repository = SysMLRepository(client)
        elements = repository.list_elements(imported.project_id, imported.commit_id)
    contract = KernelContract.from_layers(ROOT)
    ontology = validate_ontology_bindings(contract, elements, bundle.element_sources)
    # The successor traversal skips a typing or specialization relationship that names no
    # target, as a reference the serializer omitted because it names a standard-library
    # element. Assert that every such skip is one, over the served corpus.
    targetless = targetless_check(elements, bundle.external_references, bundle.element_sources)
    # Persist the ingestion-validated kernel identities: each file-mapped
    # ontology class whose binding resolved to exactly one API UUID carries
    # that UUID, its serializer-recorded source file, and the governed
    # declaration into the revision binding. Runtime consumers read these
    # bindings instead of re-deriving identity from element names or
    # SysML source text.
    kernel_bindings = [
        {
            "ontology_class": entry.ontology_class,
            "element_id": entry.element_ids[0],
            "source_file": entry.mapping["file"],
            "declaration": entry.mapping["declaration"],
        }
        for entry in ontology.entries
        if entry.status == "mapped" and len(entry.element_ids) == 1
    ]
    # The served model: the export this deployment serves, identified by its
    # file digest and by the content digest the full-payload read-back
    # verified element by element. The runtime refuses any other corpus.
    export_sha256 = hashlib.sha256(export_path.read_bytes()).hexdigest()
    served_model = ServedModel.from_dict({
        "schema": "de4sdv.served-model/v1",
        "source_export_sha256": export_sha256,
        "element_count": imported.element_count,
        "content_sha256": imported.content_sha256,
    })
    # The export documents: the source document of each element and the external references of the
    # same export. The API listing carries neither; an evaluation over the API reads them from the
    # binding. They must list exactly the elements the read-back holds.
    export_documents = ExportDocuments.from_export(bundle, source_export_sha256=export_sha256)
    documents_problem = export_documents.problem_for(elements)
    report = {
        "schema": "de4sdv-full-model-semantic-validation/v2",
        "git_commit": head,
        "sysml_project_id": imported.project_id,
        "sysml_commit_id": imported.commit_id,
        "source_export_sha256": export_sha256,
        "served_model": served_model.to_dict(),
        "export_documents": export_documents.summary(),
        "export_scope": "candidate" if candidate else "full-model",
        "source_document_count": len(set(bundle.element_sources.values())),
        "element_count": imported.element_count,
        "internal_reference_count": imported.internal_reference_count,
        "external_reference_count": len(bundle.external_references),
        "source_manifest": list(bundle.source_manifest),
        "external_references": list(bundle.external_references),
        "kernel_binding_validation": ontology.to_dict(),
        "targetless_relationship_check": targetless,
        "semantic_authority": contract.identity.to_dict(),
    }
    cross_check = cross_check_model_provider(contract, kernel_bindings, root=ROOT)
    report["model_provider_cross_check"] = cross_check
    _write_json(report_path, report)
    if not ontology.passed:
        raise RuntimeError(
            "kernel/API binding validation failed closed: "
            f"{ontology.summary}; report={report_path}"
        )
    if cross_check["classification"] == "BLOCKING_MISMATCH":
        raise RuntimeError(
            "model-built contract vs projection kernel binding cross-check failed closed: "
            f"{len(cross_check['mismatches'])} mismatch(es), "
            f"{len(cross_check['duplicate_providers'])} conflicting provider(s); "
            f"report={report_path}"
        )
    if documents_problem is not None:
        raise RuntimeError(f"export documents refused: {documents_problem}; report={report_path}")
    if not targetless["passed"]:
        raise RuntimeError(
            "target-less relationship check failed closed: "
            f"{targetless['violation_count']} of {targetless['targetless']} relationships that name "
            "no target are not recorded standard-library references "
            f"(first: {targetless['violations'][0]}); report={report_path}"
        )
    binding = RevisionBinding(
        git_repository=git_repository,
        git_commit=head,
        sysml_project_id=imported.project_id,
        sysml_commit_id=imported.commit_id,
        import_timestamp=datetime.now(timezone.utc).isoformat(),
        import_tool_version="de4sdv-full-model-import/1+official-syside-json",
        semantic_validation="passed",
        semantic_authority=contract.identity,
        scope="candidate" if candidate else "full-model",
        kernel_bindings=tuple(
            KernelElementBinding.from_dict(item) for item in kernel_bindings
        ),
        served_model=served_model,
        export_documents=export_documents,
    )
    # The binding is written only when it loads: the invariants of RevisionBinding.from_dict (the export
    # documents record the export its served model names) hold for what the runtime reads.
    document = binding.to_dict()
    try:
        RevisionBinding.from_dict(json.loads(json.dumps(document)))
    except ValueError as exc:
        raise RuntimeError(f"the revision binding does not load: {exc}; report={report_path}") from exc
    _write_json(binding_path, document)
    if corpus_snapshot_dir is not None:
        write_binding_corpus_snapshot(
            binding,
            elements,
            api_url=corpus_snapshot_endpoint_url or api_url,
            directory=corpus_snapshot_dir,
        )
    # A summary, never the binding itself: its export documents are about 11 MB.
    return {
        "binding": str(binding_path),
        "binding_sha256": "sha256:" + hashlib.sha256(binding_path.read_bytes()).hexdigest(),
        "served_model": served_model.to_dict(),
        "export_documents": export_documents.summary(),
        "semantic_report": str(report_path),
        "kernel_binding_summary": ontology.summary,
        "element_count": imported.element_count,
        "internal_reference_count": imported.internal_reference_count,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--export", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--project-name")
    parser.add_argument("--git-repository", default="de4sdv/DE4SDV")
    parser.add_argument(
        "--api-host-header",
        help=(
            "Explicit Host header for direct (non-proxied) API calls; required "
            "when the API's AllowedHostsFilter does not accept the raw address."
        ),
    )
    parser.add_argument(
        "--api-timeout-seconds",
        type=float,
        default=DEFAULT_API_TIMEOUT_SECONDS,
        help=(
            "Longest silence tolerated on one API request, in seconds. The whole "
            "baseline is one commit request that the API answers only when it is "
            "persisted; size this for the slowest production import, not for the "
            "CI runner."
        ),
    )
    parser.add_argument(
        "--candidate",
        action="store_true",
        help=(
            "Emit a candidate-scope binding instead of full-model. A candidate "
            "binding proves the isolated committed-candidate path (Increment B) "
            "without touching the published accepted-baseline selection and "
            "without implying review approval."
        ),
    )
    parser.add_argument(
        "--corpus-snapshot-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory where the verified API read-back element corpus "
            "is written as an identity- and served-model-bound snapshot for "
            "read-only validators of this exact immutable commit."
        ),
    )
    parser.add_argument(
        "--corpus-snapshot-endpoint-url",
        default=None,
        help=(
            "Optional API base URL to bind into the snapshot's endpoint digest "
            "(defaults to --api-url). Used by deployment scripts that import "
            "over a container bridge IP while the consumer reads over an "
            "internal service hostname such as http://sysml2-api:9000."
        ),
    )
    args = parser.parse_args()
    result = run_import(
        api_url=args.api_url,
        candidate=args.candidate,
        export_path=args.export,
        binding_path=args.binding,
        report_path=args.report,
        project_name=args.project_name,
        git_repository=args.git_repository,
        api_host_header=args.api_host_header,
        api_timeout_seconds=args.api_timeout_seconds,
        corpus_snapshot_dir=args.corpus_snapshot_dir,
        corpus_snapshot_endpoint_url=args.corpus_snapshot_endpoint_url,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

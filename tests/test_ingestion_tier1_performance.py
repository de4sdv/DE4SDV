"""Regression tests for Tier 1 ingestion pipeline optimizations.

Verifies:
- Single paginated API read-back inside ``import_baseline`` + ``run_import``
  (no duplicate listing per import; fail-closed on missing/duplicate IDs;
  API values, never export values, flow into downstream checks).
- Identity- and served-model-bound API read-back snapshots written by the
  importer and reused by read-only consumers (with fail-closed fallback on
  any checksum, identity, endpoint, or served-model mismatch).
- Privileged workflow wiring: Hibernate SQL logging disabled via guarded
  patch, ephemeral CI PostgreSQL tuned before API start, shared out-of-tree
  snapshot directory wired through all three imports and five consumers,
  and independent candidate transactions/imports preserved.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import inspect
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/privileged-full-model-api-ingestion.yml"
SNAPSHOT_DIR_ARG = "/tmp/de4sdv-semantic-snapshots"


def _two_element_bundle(git_commit: str = "a" * 40):
    from de4sdv.sysml_api.baseline import build_export_bundle

    parent_id = "00000000-0000-4000-8000-000000000001"
    child_id = "00000000-0000-4000-8000-000000000002"
    return build_export_bundle(
        git_commit=git_commit,
        source_documents={
            "model/a.sysml": [
                {
                    "@type": "Package",
                    "@id": parent_id,
                    "declaredName": "A",
                    "ownedElement": [{"@id": child_id}],
                },
                {
                    "@type": "LiteralRational",
                    "@id": child_id,
                    "value": 0,
                },
            ]
        },
    )


def _api_padded_readback(bundle) -> list[dict]:
    """Simulate API schema padding + float spelling distinct from raw export dicts."""
    padded = []
    for element in bundle.elements.values():
        item = {**element, "qualifiedName": None, "documentation": [], "aliasIds": []}
        if item["@type"] == "LiteralRational":
            item["value"] = 0.0
        padded.append(item)
    return padded


class _CountingImportClient:
    def __init__(
        self,
        readback: list[dict],
        *,
        base_url: str = "http://127.0.0.1:9000",
        project_id: str = "proj-1",
        commit_id: str = "commit-1",
    ) -> None:
        self.base_url = base_url
        self.readback = readback
        self.project_id = project_id
        self.commit_id = commit_id
        self.requests: list[tuple[str, str, object | None]] = []
        self.get_all_paths: list[str] = []

    def request(self, method: str, path: str, payload: object | None = None) -> object:
        self.requests.append((method, path, payload))
        if path == "/projects":
            return {"@id": self.project_id, "@type": "Project"}
        if path == f"/projects/{self.project_id}/commits":
            return {"@id": self.commit_id, "@type": "Commit"}
        raise AssertionError(f"unexpected request: {method} {path}")

    def get_all(self, path: str) -> list[dict]:
        self.get_all_paths.append(path)
        return [dict(item) for item in self.readback]


# ---------------------------------------------------------------------------
# 1. Single paginated read-back & fail-closed identity handling
# ---------------------------------------------------------------------------


def test_import_baseline_paginates_at_1000_and_returns_exact_api_readback() -> None:
    from de4sdv.sysml_api.ingestion import READBACK_PAGE_SIZE, import_baseline

    bundle = _two_element_bundle()
    padded = _api_padded_readback(bundle)
    client = _CountingImportClient(padded)

    result = import_baseline(client, bundle, project_name="DE4SDV test")

    assert READBACK_PAGE_SIZE == 1000
    assert client.get_all_paths == [
        "/projects/proj-1/commits/commit-1/elements?page[size]=1000"
    ]
    assert result.readback_elements is not None
    assert list(result.readback_elements) == padded
    # Returned objects carry API padding/spelling, proving they came from API read-back.
    literal = next(e for e in result.readback_elements if e["@type"] == "LiteralRational")
    assert isinstance(literal["value"], float) and "qualifiedName" in literal


def test_import_baseline_fails_closed_on_missing_or_duplicate_readback_id() -> None:
    from de4sdv.sysml_api.errors import BaselineImportError
    from de4sdv.sysml_api.ingestion import import_baseline

    bundle = _two_element_bundle()
    valid = _api_padded_readback(bundle)

    missing_id = [*valid, {"@type": "Package", "declaredName": "Anonymous"}]
    with pytest.raises(BaselineImportError, match="did not contain an identity"):
        import_baseline(_CountingImportClient(missing_id), bundle, project_name="t")

    duplicate_id = [*valid, dict(valid[0])]
    with pytest.raises(BaselineImportError, match="duplicate element identity"):
        import_baseline(_CountingImportClient(duplicate_id), bundle, project_name="t")


def test_run_import_reads_api_once_and_writes_verified_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from de4sdv.semantic.corpus_cache import load_binding_corpus_snapshot
    from de4sdv.sysml_api.revisions import RevisionBinding
    from scripts import import_sysml_api_baseline as importer

    head = "b" * 40
    bundle = _two_element_bundle(git_commit=head)
    padded = _api_padded_readback(bundle)
    export_path = tmp_path / "export.json"
    export_path.write_text(json.dumps({"synthetic": True}), encoding="utf-8")
    snapshot_dir = tmp_path / "snapshots"
    client = _CountingImportClient(padded, base_url="http://127.0.0.1:9000")

    seen_elements: list[list[dict]] = []
    passing = SimpleNamespace(
        passed=True, summary={"unresolved": 0, "ambiguous": 0}, entries=[],
        to_dict=lambda: {"passed": True, "summary": {"unresolved": 0, "ambiguous": 0}},
    )

    def capture_ontology(contract, elements, sources):
        seen_elements.append(list(elements))
        return passing

    monkeypatch.setattr(importer, "_git_head", lambda: head)
    monkeypatch.setattr(importer.BaselineExportBundle, "load", staticmethod(lambda p: bundle))
    monkeypatch.setattr(
        importer.BaselineManifest,
        "discover",
        staticmethod(lambda r: SimpleNamespace(to_dicts=lambda: ())),
    )
    monkeypatch.setattr(importer, "ApiClient", lambda *a, **k: client)
    monkeypatch.setattr(importer, "validate_ontology_bindings", capture_ontology)
    monkeypatch.setattr(
        importer, "cross_check_model_provider",
        lambda *a, **k: {"classification": "EQUIVALENT"},
    )
    monkeypatch.setattr(
        importer, "targetless_check",
        lambda *a, **k: {"passed": True, "targetless": 0, "standard_library": 0, "violation_count": 0, "violations": []},
    )

    binding_path = tmp_path / "binding.json"
    report_path = tmp_path / "report.json"
    importer.run_import(
        api_url="http://127.0.0.1:9000",
        export_path=export_path,
        binding_path=binding_path,
        report_path=report_path,
        project_name="test-baseline",
        git_repository="de4sdv/DE4SDV",
        corpus_snapshot_dir=snapshot_dir,
    )

    # Exactly ONE full listing over HTTP (duplicate read-back eliminated).
    assert client.get_all_paths == [
        "/projects/proj-1/commits/commit-1/elements?page[size]=1000"
    ]
    # Ontology validation consumed API read-back objects (with API padding), never export dicts.
    assert seen_elements == [padded]
    # Snapshot written and verified against the saved binding + served_model.
    binding = RevisionBinding.load(binding_path)
    loaded = load_binding_corpus_snapshot(
        binding, api_url="http://127.0.0.1:9000", directory=snapshot_dir
    )
    assert loaded == padded


def test_run_import_writes_no_snapshot_when_validation_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from scripts import import_sysml_api_baseline as importer

    head = "b" * 40
    bundle = _two_element_bundle(git_commit=head)
    padded = _api_padded_readback(bundle)
    export_path = tmp_path / "export.json"
    export_path.write_text(json.dumps({"synthetic": True}), encoding="utf-8")
    snapshot_dir = tmp_path / "snapshots"
    client = _CountingImportClient(padded, base_url="http://127.0.0.1:9000")

    failing = SimpleNamespace(
        passed=False, summary={"unresolved": 1, "ambiguous": 0}, entries=[],
        to_dict=lambda: {"passed": False, "summary": {"unresolved": 1, "ambiguous": 0}},
    )
    monkeypatch.setattr(importer, "_git_head", lambda: head)
    monkeypatch.setattr(importer.BaselineExportBundle, "load", staticmethod(lambda p: bundle))
    monkeypatch.setattr(
        importer.BaselineManifest,
        "discover",
        staticmethod(lambda r: SimpleNamespace(to_dicts=lambda: ())),
    )
    monkeypatch.setattr(importer, "ApiClient", lambda *a, **k: client)
    monkeypatch.setattr(importer, "validate_ontology_bindings", lambda *a, **k: failing)
    monkeypatch.setattr(
        importer, "cross_check_model_provider",
        lambda *a, **k: {"classification": "EQUIVALENT"},
    )
    monkeypatch.setattr(
        importer, "targetless_check",
        lambda *a, **k: {"passed": True, "targetless": 0, "standard_library": 0, "violation_count": 0, "violations": []},
    )

    with pytest.raises(RuntimeError, match="kernel/API binding validation failed closed"):
        importer.run_import(
            api_url="http://127.0.0.1:9000",
            export_path=export_path,
            binding_path=tmp_path / "binding.json",
            report_path=tmp_path / "report.json",
            project_name="t",
            git_repository="de4sdv/DE4SDV",
            corpus_snapshot_dir=snapshot_dir,
        )

    assert not (tmp_path / "binding.json").exists()
    assert not snapshot_dir.exists() or list(snapshot_dir.iterdir()) == []


# ---------------------------------------------------------------------------
# 2. Binding-verified snapshot security & cross-compatibility with corpus_cache
# ---------------------------------------------------------------------------


def _binding_with_served_model(
    elements: list[dict],
    *,
    git_commit: str = "c" * 40,
    project_id: str = "proj-a",
    commit_id: str = "commit-a",
    scope: str = "full-model",
):
    from de4sdv.sysml_api.revisions import RevisionBinding
    from de4sdv.sysml_api.served_model import served_model_digest
    from tests.model_contract_fixtures import binding_dict

    doc = binding_dict(
        git_commit=git_commit,
        sysml_project_id=project_id,
        sysml_commit_id=commit_id,
        scope=scope,
    )
    doc["served_model"] = {
        "schema": "de4sdv.served-model/v1",
        "source_export_sha256": "e" * 64,
        "element_count": len(elements),
        "content_sha256": served_model_digest(elements),
    }
    return RevisionBinding.from_dict(doc)


def test_binding_snapshot_interoperates_with_service_cache_and_fails_closed(
    tmp_path: Path,
) -> None:
    from de4sdv.semantic import corpus_cache as cc
    from de4sdv.sysml_api.repository import SysMLRepository
    from tests.model_contract_fixtures import model_service

    bundle = _two_element_bundle(git_commit="c" * 40)
    elements = _api_padded_readback(bundle)
    binding = _binding_with_served_model(elements)
    api_url = "http://127.0.0.1:9000"

    # Refuses writing mismatched elements.
    wrong = [dict(elements[0]), {**elements[1], "value": 99.0}]
    with pytest.raises(ValueError, match="served_model"):
        cc.write_binding_corpus_snapshot(binding, wrong, api_url=api_url, directory=tmp_path)

    # Valid write is readable by BOTH load_binding_corpus_snapshot and service-level load_corpus_snapshot.
    path = cc.write_binding_corpus_snapshot(binding, elements, api_url=api_url, directory=tmp_path)
    assert cc.load_binding_corpus_snapshot(binding, api_url=api_url, directory=tmp_path) == elements

    service_client = _CountingImportClient([], base_url=api_url)
    service = model_service(binding, SysMLRepository(service_client), expected_git_revision="c" * 40)
    assert cc.load_corpus_snapshot(service, directory=tmp_path) == elements

    # Wrong endpoint or distinct commit misses cleanly.
    assert cc.load_binding_corpus_snapshot(binding, api_url="http://127.0.0.1:9001", directory=tmp_path) is None
    other_binding = _binding_with_served_model(elements, project_id="proj-b", commit_id="commit-b")
    assert cc.load_binding_corpus_snapshot(other_binding, api_url=api_url, directory=tmp_path) is None

    # Tampered payload with recomputed sidecar still fails closed on served_model digest.
    data = json.loads(path.read_text(encoding="utf-8"))
    data["elements"][0]["declaredName"] = "TAMPERED"
    path.write_text(json.dumps(data), encoding="utf-8")
    path.with_suffix(".json.sha256").write_text(
        hashlib.sha256(path.read_bytes()).hexdigest(), encoding="utf-8"
    )
    assert cc.load_binding_corpus_snapshot(binding, api_url=api_url, directory=tmp_path) is None

    # Binding without served_model never adopts a snapshot.
    from de4sdv.sysml_api.revisions import RevisionBinding
    from tests.model_contract_fixtures import binding_dict

    unserved = RevisionBinding.from_dict(
        binding_dict(git_commit="c" * 40, sysml_project_id="proj-a", sysml_commit_id="commit-a")
    )
    assert cc.load_binding_corpus_snapshot(unserved, api_url=api_url, directory=tmp_path) is None


def test_mc14_reuses_verified_candidate_snapshots_with_zero_api_listings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from de4sdv.semantic.corpus_cache import write_binding_corpus_snapshot
    import scripts.verify_reimport_correspondence as vrc

    sha = "d" * 40
    api_url = "http://127.0.0.1:9000"
    elements_a = [
        {"@id": "11111111-0000-4000-8000-000000000001", "@type": "VerificationCaseUsage", "declaredShortName": "VC-AEBS-009D-01", "declaredName": "v1"},
        {"@id": "11111111-0000-4000-8000-000000000002", "@type": "VerificationCaseDefinition", "declaredShortName": "VC-AEBS-009D-DE", "declaredName": "d"},
        {"@id": "11111111-0000-4000-8000-000000000003", "@type": "Subclassification", "subclassifier": {"@id": "11111111-0000-4000-8000-000000000001"}, "superclassifier": {"@id": "11111111-0000-4000-8000-000000000002"}},
    ]
    elements_b = [
        {"@id": "22222222-0000-4000-8000-000000000001", "@type": "VerificationCaseUsage", "declaredShortName": "VC-AEBS-009D-01", "declaredName": "v1"},
        {"@id": "22222222-0000-4000-8000-000000000002", "@type": "VerificationCaseDefinition", "declaredShortName": "VC-AEBS-009D-DE", "declaredName": "d"},
        {"@id": "22222222-0000-4000-8000-000000000003", "@type": "Subclassification", "subclassifier": {"@id": "22222222-0000-4000-8000-000000000001"}, "superclassifier": {"@id": "22222222-0000-4000-8000-000000000002"}},
    ]
    binding_a = _binding_with_served_model(
        elements_a, git_commit=sha, project_id="proj-a", commit_id="commit-a", scope="candidate"
    )
    binding_b = _binding_with_served_model(
        elements_b, git_commit=sha, project_id="proj-b", commit_id="commit-b", scope="candidate"
    )
    path_a = tmp_path / "binding-a.json"
    path_b = tmp_path / "binding-b.json"
    path_a.write_text(json.dumps(binding_a.to_dict()), encoding="utf-8")
    path_b.write_text(json.dumps(binding_b.to_dict()), encoding="utf-8")

    snap_dir = tmp_path / "snapshots"
    write_binding_corpus_snapshot(binding_a, elements_a, api_url=api_url, directory=snap_dir)
    snap_b = write_binding_corpus_snapshot(binding_b, elements_b, api_url=api_url, directory=snap_dir)

    live_calls: list[tuple[str, str]] = []

    class _SpyRepo:
        def __init__(self, _client):
            pass

        def list_elements(self, project_id: str, commit_id: str):
            live_calls.append((project_id, commit_id))
            return elements_a if project_id == "proj-a" else elements_b

    monkeypatch.setattr(vrc, "SysMLRepository", _SpyRepo)
    monkeypatch.setattr(vrc, "ApiClient", lambda url, timeout=600.0: None)

    report = vrc.verify(
        api_url, path_a, path_b,
        required_identities=("VC-AEBS-009D-DE", "VC-AEBS-009D-01"),
        corpus_snapshot_dir=snap_dir,
    )
    assert report["passed"] is True
    assert report["uuid_attribution"]["differing_uuids"] == 2
    assert live_calls == []

    # Corrupting tx-b's sidecar causes fallback ONLY for tx-b.
    snap_b.with_suffix(".json.sha256").write_text("0" * 64, encoding="utf-8")
    report_fallback = vrc.verify(
        api_url, path_a, path_b,
        required_identities=("VC-AEBS-009D-DE", "VC-AEBS-009D-01"),
        corpus_snapshot_dir=snap_dir,
    )
    assert report_fallback["passed"] is True
    assert live_calls == [("proj-b", "commit-b")]


def test_pilot_readback_reuses_verified_snapshot_and_falls_back_on_corrupt_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from de4sdv.semantic.corpus_cache import write_binding_corpus_snapshot
    import scripts.verify_pilot_readback as vpr
    from tests.test_candidate_export_correspondence_readback import (
        LIBRARY_DEFINITION_ANCHOR,
        LIBRARY_USAGE_SET_ANCHOR,
        _full_pilot_import,
    )

    sha = "e" * 40
    api_url = "http://127.0.0.1:9000"
    id_counts: dict[str, int] = {}
    elements = []
    for item in _full_pilot_import():
        copy = dict(item)
        ident = str(copy.get("@id") or "")
        count = id_counts.get(ident, 0)
        id_counts[ident] = count + 1
        if count > 0:
            copy["@id"] = f"{ident}-{count}"
        elements.append(copy)
    binding = _binding_with_served_model(
        elements, git_commit=sha, project_id="proj-pilot", commit_id="commit-pilot", scope="candidate"
    )
    binding_path = tmp_path / "binding.json"
    binding_path.write_text(json.dumps(binding.to_dict()), encoding="utf-8")
    export_path = tmp_path / "candidate-export.json"
    export_path.write_text(
        json.dumps(
            {
                "schema": "de4sdv-sysml-api-baseline-export/v1",
                "git_commit": sha,
                "library_anchors": {
                    "VerificationCases::VerificationCase": LIBRARY_DEFINITION_ANCHOR,
                    "VerificationCases::verificationCases": LIBRARY_USAGE_SET_ANCHOR,
                },
                "external_references": [],
            }
        ),
        encoding="utf-8",
    )
    snap_dir = tmp_path / "snapshots"
    snap_path = write_binding_corpus_snapshot(binding, elements, api_url=api_url, directory=snap_dir)

    live_calls: list[tuple[str, str]] = []

    class _SpyRepo:
        def __init__(self, _client):
            pass

        def list_elements(self, project_id: str, commit_id: str):
            live_calls.append((project_id, commit_id))
            return list(elements)

    monkeypatch.setattr(vpr, "SysMLRepository", _SpyRepo)
    monkeypatch.setattr(vpr, "ApiClient", lambda url, timeout=600.0: None)
    out = tmp_path / "pilot.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "verify_pilot_readback.py",
            "--api-url", api_url,
            "--binding", str(binding_path),
            "--export", str(export_path),
            "--corpus-snapshot-dir", str(snap_dir),
            "--output", str(out),
        ],
    )
    assert vpr.main() == 0
    assert json.loads(out.read_text(encoding="utf-8"))["passed"] is True
    assert live_calls == []

    # Corrupt sidecar -> clean fallback to live HTTP listing.
    snap_path.with_suffix(".json.sha256").write_text("0" * 64, encoding="utf-8")
    assert vpr.main() == 0
    assert live_calls == [("proj-pilot", "commit-pilot")]


def test_mcp_validator_wires_snapshot_on_parent_runtime_and_stdio_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import anyio
    import scripts.validate_semantic_mcp as vsm
    from de4sdv.semantic import corpus_cache, deployment_runtime

    sha = "f" * 40
    elements = _api_padded_readback(_two_element_bundle(git_commit=sha))
    binding = _binding_with_served_model(
        elements, git_commit=sha, project_id="proj-m", commit_id="commit-m", scope="full-model"
    )
    binding_path = tmp_path / "binding.json"
    binding_path.write_text(json.dumps(binding.to_dict()), encoding="utf-8")
    snap_dir = tmp_path / "snapshots"

    installed_calls: list[Path] = []
    captured_params: list[object] = []

    class _FakeRuntime:
        def __init__(self):
            self.binding = binding
            self.repository = object()
            self.semantic_authority_id = binding.semantic_authority.id

    class _StopAfterSpawn(Exception):
        pass

    monkeypatch.setattr(deployment_runtime, "build_deployment_runtime", lambda *a, **k: _FakeRuntime())
    monkeypatch.setattr(
        corpus_cache,
        "install_corpus_snapshot",
        lambda rt, *, directory=None: installed_calls.append(Path(directory)) or True,
    )

    def fake_stdio_client(params):
        captured_params.append(params)
        raise _StopAfterSpawn

    monkeypatch.setattr(vsm, "stdio_client", fake_stdio_client)

    with pytest.raises(_StopAfterSpawn):
        anyio.run(
            lambda: vsm.run_mcp_validation(
                api_url="http://127.0.0.1:9000",
                binding_path=binding_path,
                expected_git_revision=sha,
                corpus_snapshot_dir=snap_dir,
            )
        )

    assert installed_calls == [snap_dir.resolve()]
    assert len(captured_params) == 1
    assert captured_params[0].env["DE4SDV_SEMANTIC_SNAPSHOT_DIR"] == str(snap_dir.resolve())


def test_scope_validator_wires_snapshot_dir_when_supplied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scripts.validate_product_line_scope_api as vps
    from de4sdv.semantic import corpus_cache

    sha = "1" * 40
    bundle = _two_element_bundle(git_commit=sha)
    elements = _api_padded_readback(bundle)
    binding = _binding_with_served_model(
        elements, git_commit=sha, project_id="proj-s", commit_id="commit-s", scope="full-model"
    )
    binding_path = tmp_path / "binding.json"
    binding_path.write_text(json.dumps(binding.to_dict()), encoding="utf-8")
    export_path = tmp_path / "export.json"
    export_path.write_text("{}", encoding="utf-8")
    snap_dir = tmp_path / "snapshots"

    installed_dirs: list[Path] = []

    class _FakeRuntime:
        def _elements(self):
            return elements

        def authority_status(self):
            return {"served_model_check": "passed"}

    monkeypatch.setattr(vps, "_git_head", lambda: sha)
    monkeypatch.setattr(vps, "selected_runtime", lambda **k: _FakeRuntime())
    monkeypatch.setattr(vps.BaselineExportBundle, "load", staticmethod(lambda p: bundle))
    monkeypatch.setattr(
        vps.BaselineManifest,
        "discover",
        staticmethod(lambda r: SimpleNamespace(to_dicts=lambda: ())),
    )
    monkeypatch.setattr(
        vps, "validate_scope_elements",
        lambda elems, sources: {"binding_stage": "ok", "planned_reference_members": []},
    )
    monkeypatch.setattr(
        vps, "member_product_applications",
        lambda *a, **k: {"configurations": []},
    )
    monkeypatch.setattr(
        corpus_cache,
        "install_corpus_snapshot",
        lambda rt, *, directory=None: installed_dirs.append(Path(directory)) or True,
    )

    report = vps.validate_api_scope(
        api_url="http://127.0.0.1:9000",
        binding_path=binding_path,
        export_path=export_path,
        corpus_snapshot_dir=snap_dir,
    )
    assert installed_dirs == [snap_dir]
    assert report["api_element_count"] == len(elements)


def test_semantic_queries_validator_wires_snapshot_dir_when_supplied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scripts.validate_full_model_semantic_queries as vq
    from de4sdv.semantic import corpus_cache, deployment_runtime

    sha = "2" * 40
    elements = _api_padded_readback(_two_element_bundle(git_commit=sha))
    binding = _binding_with_served_model(
        elements, git_commit=sha, project_id="proj-q", commit_id="commit-q", scope="full-model"
    )
    binding_path = tmp_path / "binding.json"
    binding_path.write_text(json.dumps(binding.to_dict()), encoding="utf-8")
    report_path = tmp_path / "semantic-report.json"
    report_path.write_text(
        json.dumps(
            {
                "git_commit": sha,
                "sysml_project_id": "proj-q",
                "sysml_commit_id": "commit-q",
                "source_document_count": 3,
                "kernel_binding_validation": {"passed": True},
                "semantic_authority": binding.semantic_authority.to_dict(),
            }
        ),
        encoding="utf-8",
    )
    snap_dir = tmp_path / "snapshots"
    installed_dirs: list[Path] = []

    class _StopAfterInstall(Exception):
        pass

    class _FakeImpact:
        def impact(self, identifier, git_revision):
            raise _StopAfterInstall

    class _FakeRuntime:
        impact_service = _FakeImpact()

    monkeypatch.setattr(vq, "_git_head", lambda: sha)
    monkeypatch.setattr(deployment_runtime, "build_deployment_runtime", lambda *a, **k: _FakeRuntime())
    monkeypatch.setattr(
        corpus_cache,
        "install_corpus_snapshot",
        lambda rt, *, directory=None: installed_dirs.append(Path(directory)) or True,
    )

    with pytest.raises(_StopAfterInstall):
        vq.run_queries(
            api_url="http://127.0.0.1:9000",
            binding_path=binding_path,
            semantic_report_path=report_path,
            corpus_snapshot_dir=snap_dir,
        )
    assert installed_dirs == [snap_dir]


# ---------------------------------------------------------------------------
# 3. Privileged ingestion workflow Tier 1 wiring invariants
# ---------------------------------------------------------------------------


def _workflow_steps() -> list[dict]:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return workflow["jobs"]["ingest-and-validate"]["steps"]


def _step_by_name(name: str) -> dict:
    matches = [s for s in _workflow_steps() if s.get("name") == name]
    assert len(matches) == 1, name
    return matches[0]


def test_workflow_disables_hibernate_sql_logging_with_guarded_patch(tmp_path: Path) -> None:
    step = _step_by_name("Build pinned Systems Modeling API service")
    run = step["run"]
    assert 'hibernate.show_sql" value="false"' in run
    assert 'hibernate.format_sql" value="false"' in run

    # Execute the exact patch lines against a synthetic persistence.xml.
    conf = tmp_path / "persistence.xml"
    conf.write_text(
        '<properties>\n'
        '  <property name="hibernate.hbm2ddl.auto" value="create-drop"/>\n'
        '  <property name="hibernate.show_sql" value="true"/>\n'
        '  <property name="hibernate.format_sql" value="true"/>\n'
        '</properties>\n',
        encoding="utf-8",
    )
    patch_lines = [
        line for line in run.splitlines()
        if any(tok in line for tok in ("grep -q", "sed -i", "-e 's/hibernate.", '"$CONF"'))
    ]
    script = f'CONF="{conf}"\n' + "\n".join(patch_lines)
    # Use portable GNU/BSD sed test via python if running on BSD sed (macOS),
    # or test directly on Linux. Here we execute with GNU-compatible sed flags.
    if sys.platform == "darwin":
        script = script.replace("sed -i \\", "sed -i '' \\")
    result = subprocess.run(["bash", "-e", "-c", script], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    patched = conf.read_text(encoding="utf-8")
    assert 'hibernate.show_sql" value="false"' in patched
    assert 'hibernate.format_sql" value="false"' in patched
    assert 'hibernate.hbm2ddl.auto" value="create-drop"' in patched

    # Fail-closed: a drifted persistence.xml missing either expected property fails nonzero.
    for missing in ("show_sql", "format_sql"):
        drifted = tmp_path / f"drifted-{missing}.xml"
        drifted.write_text(
            '<properties>\n'
            + ("" if missing == "show_sql" else '  <property name="hibernate.show_sql" value="true"/>\n')
            + ("" if missing == "format_sql" else '  <property name="hibernate.format_sql" value="true"/>\n')
            + '</properties>\n',
            encoding="utf-8",
        )
        drifted_script = f'CONF="{drifted}"\n' + "\n".join(patch_lines)
        if sys.platform == "darwin":
            drifted_script = drifted_script.replace("sed -i \\", "sed -i '' \\")
        drifted_res = subprocess.run(["bash", "-e", "-c", drifted_script], capture_output=True, text=True)
        assert drifted_res.returncode != 0, f"expected fail-closed refusal when {missing} is missing"


def test_workflow_tunes_ephemeral_ci_postgres_before_starting_api() -> None:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    pg_options = workflow["jobs"]["ingest-and-validate"]["services"]["postgres"]["options"]
    assert "--shm-size=1g" in pg_options
    steps = _workflow_steps()
    names = [s.get("name") for s in steps]
    tune_name = "Tune ephemeral CI PostgreSQL"
    assert names.index(tune_name) < names.index("Start pinned Systems Modeling API service")
    step = _step_by_name(tune_name)
    assert step.get("env") == {"POSTGRES_CONTAINER": "${{ job.services.postgres.id }}"}
    run = step["run"]
    for setting in (
        "ALTER SYSTEM SET synchronous_commit = off;",
        "ALTER SYSTEM SET full_page_writes = off;",
        "ALTER SYSTEM SET checkpoint_timeout = '30min';",
        "ALTER SYSTEM SET max_wal_size = '4GB';",
        "SELECT pg_reload_conf();",
    ):
        assert setting in run, setting


def test_workflow_wires_shared_snapshot_dir_and_preserves_independent_transactions() -> None:
    steps = _workflow_steps()
    expected_steps = (
        "Import and validate exact API revision",
        "Exercise production semantic concerns and the successor parity",
        "Validate governed product-line scope through API identity",
        "Exercise read-only semantic MCP tools",
        "Import candidate transaction 1 into a distinct API project",
        "Import candidate transaction 2 into a second distinct API project",
        "MC-14 correspondence across the two independent transactions",
        "Verify pilot read-back against candidate transaction 1",
    )
    for name in expected_steps:
        run = re.sub(r"\\\n\s*", " ", _step_by_name(name)["run"])
        assert f"--corpus-snapshot-dir {SNAPSHOT_DIR_ARG}" in run, name

    # Two independent serializer transactions + three distinct API import invocations preserved.
    all_runs = [re.sub(r"\\\n\s*", " ", s.get("run") or "") for s in steps]
    assert sum("scripts/prepare_candidate_export.py" in r for r in all_runs) == 2
    assert sum("scripts/import_sysml_api_baseline.py" in r for r in all_runs) == 3

    # Also spy-parse the two candidate verification commands against their REAL parsers.
    class _Parsed(Exception):
        pass

    for name in (
        "MC-14 correspondence across the two independent transactions",
        "Verify pilot read-back against candidate transaction 1",
    ):
        joined = re.sub(r"\\\n\s*", " ", _step_by_name(name)["run"])
        cmd_line = next(line.strip() for line in joined.splitlines() if line.strip().startswith("python scripts/"))
        argv = shlex.split(cmd_line)
        module = importlib.import_module("scripts." + Path(argv[1]).stem)
        captured = {}
        real_parse = argparse.ArgumentParser.parse_args

        def spy(self, args=None, namespace=None):
            captured["ns"] = real_parse(self, args, namespace)
            raise _Parsed

        orig = argparse.ArgumentParser.parse_args
        orig_argv = sys.argv
        try:
            argparse.ArgumentParser.parse_args = spy  # type: ignore[assignment]
            sys.argv = argv[1:]
            with pytest.raises(_Parsed):
                if inspect.signature(module.main).parameters:
                    module.main(argv[2:])
                else:
                    module.main()
        finally:
            argparse.ArgumentParser.parse_args = orig  # type: ignore[assignment]
            sys.argv = orig_argv
        assert str(captured["ns"].corpus_snapshot_dir) == SNAPSHOT_DIR_ARG

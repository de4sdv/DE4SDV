"""Regression tests for verifier 503-warming retries and ask-viewer v4 snapshot reuse."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from de4sdv.semantic.corpus_cache import (
    CORPUS_SNAPSHOT_FORMAT,
    write_binding_corpus_snapshot,
)
from de4sdv.sysml_api.export_documents import ExportDocuments, documents_digest
from de4sdv.sysml_api.revisions import RevisionBinding, SemanticAuthorityIdentity
from de4sdv.sysml_api.served_model import ServedModel, digest_of_element_digests, element_digests
from deployment.scripts import verify_public_api as verifier
from tools.sysml_html_viewer import ask_model_semantic as ams


def _binding_and_elements() -> tuple[RevisionBinding, list[dict]]:
    elements = [
        {"@id": "11111111-1111-1111-1111-111111111111", "@type": "Package", "name": "Root"},
        {"@id": "22222222-2222-2222-2222-222222222222", "@type": "PartDefinition", "name": "Vehicle"},
    ]
    digests = element_digests(elements)
    served = ServedModel(
        schema="de4sdv.served-model/v1",
        source_export_sha256="a" * 64,
        element_count=len(elements),
        content_sha256=digest_of_element_digests(digests),
    )
    elem_sources = {
        "11111111-1111-1111-1111-111111111111": "models/root.sysml",
        "22222222-2222-2222-2222-222222222222": "models/root.sysml",
    }
    authority = SemanticAuthorityIdentity(
        schema="de4sdv.semantic-authority/v1",
        id="sai-" + "1" * 32,
        layers=(
            (
                "de4sdv/semantic/contract-data/class-definition-projection.json",
                "sha256:" + "2" * 64,
            ),
        ),
    )
    binding = RevisionBinding(
        git_repository="de4sdv/DE4SDV",
        git_commit="b" * 40,
        sysml_project_id="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        sysml_commit_id="cccccccc-cccc-cccc-cccc-cccccccccccc",
        import_timestamp="2026-12-01T00:00:00+00:00",
        import_tool_version="test/1",
        semantic_validation="passed",
        semantic_authority=authority,
        scope="full-model",
        served_model=served,
        export_documents=ExportDocuments(
            source_export_sha256="a" * 64,
            element_sources=elem_sources,
            external_references=(),
            content_sha256=documents_digest(
                elem_sources, (), source_export_sha256="a" * 64
            ),
        ),
    )
    return binding, elements


def _full_runtime_service(
    binding: RevisionBinding,
    *,
    api_url: str = "http://sysml2-api:9000",
    network_elements: list[dict] | None = None,
):
    class _RuntimeStub:
        def __init__(self) -> None:
            self.binding = binding
            self.semantic_authority_id = binding.semantic_authority.id
            self._element_cache = None
            self.repository = SimpleNamespace(client=SimpleNamespace(base_url=api_url))
            self.network_calls = 0

        def _require_valid_revision(self) -> None:
            return None

        def corpus_matches(self, elements: list[dict]) -> bool:
            digests = element_digests(elements)
            return (
                digest_of_element_digests(digests) == self.binding.served_model.content_sha256
                and len(digests) == self.binding.served_model.element_count
            )

        def _elements(self) -> list[dict]:
            self.network_calls += 1
            if network_elements is None:
                raise AssertionError("network cold load should not have been called on v4 snapshot hit")
            self._element_cache = list(network_elements)
            return self._element_cache

    return _RuntimeStub()


def test_verifier_retries_503_warming_on_feature_configurator_and_increments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model_sha = "b" * 40
    warming_body = json.dumps({
        "status": "warming",
        "detail": "the feature model is being projected from the API revision",
    }).encode("utf-8")
    feature_ok = json.dumps({
        "source": {"kind": "sysml-v2-api", "git_commit": model_sha},
        "feature_model": {
            "tree": {"short_name": "PL-DE4SDV"},
            "features": [{"path": "platformStack.autoware"}],
            "configurations": [{"name": "cfg"}],
        },
    }).encode("utf-8")
    increments_ok = json.dumps({
        "source": {"kind": "sysml-v2-api", "git_commit": model_sha},
        "summary": {"baselined_count": 4},
        "increments": [{"id": "INC-EE-001"}],
    }).encode("utf-8")

    responses = {
        "https://viewer.example/feature-configurator.html": [(200, {}, b"DE4SDV FEATURE CONFIGURATOR")],
        "https://viewer.example/api/feature-model.json": [
            (503, {}, warming_body),
            (503, {}, warming_body),
            (200, {}, feature_ok),
        ],
        "https://viewer.example/increments.html": [(200, {}, b"DE4SDV INCREMENTS")],
        "https://viewer.example/api/increments.json": [
            (503, {}, warming_body),
            (200, {}, increments_ok),
        ],
    }
    sleeps: list[float] = []
    monkeypatch.setattr(verifier.time, "sleep", lambda dt: sleeps.append(dt))
    monkeypatch.setattr(verifier, "fetch", lambda url, timeout=60: responses[url].pop(0))

    fc = verifier.check_feature_configurator("https://viewer.example", {"baseline": {"git_commit": model_sha}})
    inc = verifier.check_increments("https://viewer.example", {"baseline": {"git_commit": model_sha}})
    assert fc == {"git_commit": model_sha, "features": 1, "configurations": 1}
    assert inc == {"git_commit": model_sha, "increments": 1, "baselined": 4}
    assert len(sleeps) == 3  # 2 warming retries on feature-model + 1 on increments


@pytest.mark.parametrize(
    "status,body",
    [
        (503, json.dumps({"status": "error", "detail": "projection crashed"}).encode("utf-8")),
        (503, b"<html>503 Service Unavailable</html>"),
        (500, json.dumps({"status": "warming"}).encode("utf-8")),
    ],
)
def test_verifier_fails_closed_immediately_on_non_warming_errors(
    monkeypatch: pytest.MonkeyPatch, status: int, body: bytes
) -> None:
    calls = 0

    def fake_fetch(url: str, timeout: float = 60):
        nonlocal calls
        calls += 1
        return status, {}, body

    monkeypatch.setattr(verifier, "fetch", fake_fetch)
    monkeypatch.setattr(
        verifier.time, "sleep", lambda _dt: pytest.fail("must not sleep on non-warming errors")
    )
    with pytest.raises(verifier.VerificationError, match=f"returned {status}"):
        verifier.fetch_projection_json("https://viewer.example/api/feature-model.json")
    assert calls == 1


def test_verifier_fails_closed_when_503_warming_exceeds_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    warming_body = json.dumps({"status": "warming", "detail": "still projecting"}).encode("utf-8")
    now = [100.0]

    def fake_monotonic() -> float:
        return now[0]

    def fake_sleep(dt: float) -> None:
        now[0] += dt

    monkeypatch.setattr(verifier.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(verifier.time, "sleep", fake_sleep)
    monkeypatch.setattr(verifier, "fetch", lambda url, timeout=60: (503, {}, warming_body))

    with pytest.raises(verifier.VerificationError, match="remained 503 warming past 5s"):
        verifier.fetch_projection_json(
            "https://viewer.example/api/feature-model.json",
            warming_timeout_seconds=5.0,
            poll_interval_seconds=2.0,
        )


def test_ask_viewer_hits_deploy_seeded_v4_corpus_snapshot_without_network_crawl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """deploy.py seeds a v4 snapshot bound to http://sysml2-api:9000; ask-viewer must hit it."""
    binding, elements = _binding_and_elements()
    snap_dir = tmp_path / "semantic-snapshots"
    monkeypatch.setattr(ams, "_snapshot_dir", lambda: snap_dir)

    seeded_path = write_binding_corpus_snapshot(
        binding,
        elements,
        api_url="http://sysml2-api:9000",
        directory=snap_dir,
    )
    assert json.loads(seeded_path.read_text(encoding="utf-8"))["format"] == CORPUS_SNAPSHOT_FORMAT

    # Real runtime shape pointing at http://sysml2-api:9000 -> cache HIT, 0 network calls.
    service = _full_runtime_service(binding, api_url="http://sysml2-api:9000")
    loaded = ams._load_elements_with_snapshot(service)
    assert loaded == elements
    assert service.network_calls == 0

    # Wrong API URL (e.g. raw bridge IP) -> cache MISS -> falls back to network and rewrites v4.
    other_url_service = _full_runtime_service(
        binding, api_url="http://172.18.0.3:9000", network_elements=elements
    )
    assert ams._snapshot_load(other_url_service) is None
    loaded_fallback = ams._load_elements_with_snapshot(other_url_service)
    assert loaded_fallback == elements
    assert other_url_service.network_calls == 1
    rewritten = json.loads(seeded_path.read_text(encoding="utf-8"))
    assert rewritten["format"] == CORPUS_SNAPSHOT_FORMAT

    # Tampered v4 snapshot -> checksum mismatch -> cache MISS.
    seeded_path.write_text(
        seeded_path.read_text(encoding="utf-8").replace("Vehicle", "VehiclX"),
        encoding="utf-8",
    )
    assert ams._snapshot_load(other_url_service) is None

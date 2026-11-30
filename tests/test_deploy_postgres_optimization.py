"""Regression tests for PostgreSQL FK indexing, compose tuning, and deploy snapshot seeding."""

from __future__ import annotations

import ast
import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from de4sdv.semantic.corpus_cache import (
    load_corpus_snapshot,
    write_binding_corpus_snapshot,
)
from de4sdv.sysml_api.export_documents import ExportDocuments, documents_digest
from de4sdv.sysml_api.revisions import RevisionBinding, SemanticAuthorityIdentity
from de4sdv.sysml_api.served_model import ServedModel, digest_of_element_digests, element_digests

REPO = Path(__file__).resolve().parents[1]
INDEX_SCRIPT = REPO / "scripts" / "ensure_sysml_api_postgres_indexes.py"
DEPLOY_SCRIPT = REPO / "deployment" / "scripts" / "deploy.py"
COMPOSE_FILE = REPO / "deployment" / "compose.yaml"
INGESTION_WORKFLOW = REPO / ".github" / "workflows" / "privileged-full-model-api-ingestion.yml"
IMPORTER_SCRIPT = REPO / "scripts" / "import_sysml_api_baseline.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_index_name_is_deterministic_within_pg_limit_and_rejects_unsafe_identifiers() -> None:
    pg_idx = _load_module("ensure_sysml_api_postgres_indexes", INDEX_SCRIPT)

    long_table = "featurereferenceexpression_ownedrelationship_extra_long_table_name"
    name_a = pg_idx.index_name_for(long_table, "class_id")
    name_b = pg_idx.index_name_for(long_table, "class_id")
    other = pg_idx.index_name_for(long_table, "dataversion_id")

    assert name_a == name_b
    assert name_a != other
    assert name_a.startswith("idx_de4sdv_fk_")
    assert len(name_a.encode("utf-8")) <= 63

    for bad in ("foo; DROP TABLE data;--", "bad-name", "public.table", "", "1starts_with_digit"):
        with pytest.raises(ValueError, match="unsafe PostgreSQL"):
            pg_idx.index_name_for(bad, "class_id")
        with pytest.raises(ValueError, match="unsafe PostgreSQL"):
            pg_idx.index_name_for("dataversion", bad)


def test_parse_discovery_and_build_statements_handle_core_class_id_and_invalid_cleanup() -> None:
    pg_idx = _load_module("ensure_sysml_api_postgres_indexes", INDEX_SCRIPT)

    raw = "\n".join(
        [
            "dataversion\tidentity_id\tcore\t",
            "workingdataversion\tdataversion_id\tcore\tidx_de4sdv_fk_deadbeefcafebabe",
            "workingdataversion\tsource_key\tcore\t",
            "featuremembership_ownedrelatedelement\tclass_id\tclass_id\t",
            # Duplicate row must be deduplicated cleanly.
            "featuremembership_ownedrelatedelement\tclass_id\tclass_id\t",
        ]
    )
    targets = pg_idx.parse_discovery_output(raw)
    assert len(targets) == 4

    stmts = pg_idx.build_index_statements(targets, concurrently=True)
    # 1 invalid DROP + 4 CREATE INDEX + 3 deduplicated ANALYZE (workingdataversion analyzed once).
    assert stmts[0] == (
        'CREATE INDEX CONCURRENTLY IF NOT EXISTS '
        f'"{pg_idx.index_name_for("dataversion", "identity_id")}" '
        'ON "public"."dataversion" ("identity_id");'
    )
    assert 'DROP INDEX CONCURRENTLY IF EXISTS "public"."idx_de4sdv_fk_deadbeefcafebabe";' in stmts
    analyze_stmts = [s for s in stmts if s.startswith("ANALYZE ")]
    assert analyze_stmts == [
        'ANALYZE "public"."dataversion";',
        'ANALYZE "public"."workingdataversion";',
        'ANALYZE "public"."featuremembership_ownedrelatedelement";',
    ]

    # Non-DE4SDV invalid index names must be refused fail-closed.
    with pytest.raises(ValueError, match="refusing to drop non-DE4SDV index"):
        pg_idx.parse_discovery_output("dataversion\tidentity_id\tcore\tdataversion_pkey\n")


def test_ensure_indexes_executes_statements_and_supports_dry_run() -> None:
    pg_idx = _load_module("ensure_sysml_api_postgres_indexes", INDEX_SCRIPT)

    seen_live: list[str] = []

    def fake_runner(sql: str) -> str:
        seen_live.append(sql)
        if len(seen_live) == 1:
            return (
                "dataversion\tidentity_id\tcore\t\n"
                "referenceusage_ownedrelationship\tclass_id\tclass_id\t\n"
            )
        return ""

    summary = pg_idx.ensure_indexes(fake_runner, concurrently=True, dry_run=False)
    assert summary["discovered_missing"] == 2
    assert summary["core_missing"] == 1
    assert summary["class_id_missing"] == 1
    assert summary["statements_executed"] == 4  # 2 CREATE + 2 ANALYZE
    assert summary["analyzed_tables"] == 2
    assert len(seen_live) == 5  # 1 discovery + 4 statements

    seen_dry: list[str] = []

    def fake_dry_runner(sql: str) -> str:
        seen_dry.append(sql)
        return "dataversion\tidentity_id\tcore\t\n"

    dry = pg_idx.ensure_indexes(fake_dry_runner, dry_run=True)
    assert dry["discovered_missing"] == 1
    assert dry["statements_planned"] == 2
    assert dry["statements_executed"] == 0
    assert len(seen_dry) == 1


def test_compose_psql_runner_detaches_stdin_and_keeps_credentials_in_container(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pg_idx = _load_module("ensure_sysml_api_postgres_indexes", INDEX_SCRIPT)

    captured: list[tuple[list[str], dict[str, Any]]] = []

    def fake_run(cmd, **kwargs):
        captured.append((list(cmd), kwargs))
        return SimpleNamespace(stdout="ok\n")

    monkeypatch.setattr(pg_idx.subprocess, "run", fake_run)
    runner = pg_idx.make_compose_psql_runner(
        compose_file=tmp_path / "compose.yaml",
        env_file=tmp_path / "sysml2-api.env",
        repo=tmp_path,
    )
    assert runner("SELECT 1;") == "ok\n"
    cmd, kwargs = captured[0]
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["check"] is True
    assert cmd[:8] == [
        "docker",
        "compose",
        "-f",
        str(tmp_path / "compose.yaml"),
        "--env-file",
        str(tmp_path / "sysml2-api.env"),
        "exec",
        "-T",
    ]
    assert "$POSTGRES_USER" in " ".join(cmd)
    assert "$POSTGRES_DB" in " ".join(cmd)
    assert cmd[-2:] == ["SELECT 1;", "\t"]


def test_snapshot_endpoint_url_override_makes_deploy_seed_hit_for_ask_viewer(tmp_path: Path) -> None:
    """Binding the snapshot to http://sysml2-api:9000 lets ask-viewer hit the seed.

    deploy.py imports over the container bridge IP (e.g. http://172.18.0.3:9000)
    while ask-viewer queries http://sysml2-api:9000. Without the endpoint override,
    ask-viewer's endpoint_sha256 check misses and re-crawls the API for ~30 min.
    """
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
        import_timestamp="2026-11-30T00:00:00+00:00",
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
    ask_viewer_service = SimpleNamespace(
        binding=binding,
        semantic_authority_id=authority.id,
        repository=SimpleNamespace(client=SimpleNamespace(base_url="http://sysml2-api:9000")),
    )

    # Control: writing with the bridge IP misses when ask-viewer reads with http://sysml2-api:9000.
    bridge_dir = tmp_path / "bridge"
    write_binding_corpus_snapshot(
        binding, elements, api_url="http://172.18.0.3:9000", directory=bridge_dir
    )
    assert load_corpus_snapshot(ask_viewer_service, directory=bridge_dir) is None

    # With endpoint URL bound to http://sysml2-api:9000, ask-viewer hits cleanly.
    seeded_dir = tmp_path / "seeded"
    write_binding_corpus_snapshot(
        binding, elements, api_url="http://sysml2-api:9000", directory=seeded_dir
    )
    loaded = load_corpus_snapshot(ask_viewer_service, directory=seeded_dir)
    assert loaded == elements


def test_importer_cli_threads_corpus_snapshot_endpoint_url(monkeypatch: pytest.MonkeyPatch) -> None:
    importer = _load_module("import_sysml_api_baseline_endpoint_test", IMPORTER_SCRIPT)
    captured: dict[str, Any] = {}

    def fake_run_import(**kwargs: Any) -> dict[str, object]:
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(importer, "run_import", fake_run_import)
    monkeypatch.setattr(
        "sys.argv",
        [
            "import_sysml_api_baseline.py",
            "--api-url",
            "http://172.18.0.3:9000",
            "--export",
            "e.json",
            "--binding",
            "b.json",
            "--report",
            "r.json",
            "--corpus-snapshot-dir",
            "/tmp/snaps",
            "--corpus-snapshot-endpoint-url",
            "http://sysml2-api:9000",
        ],
    )
    assert importer.main() == 0
    assert captured["corpus_snapshot_dir"] == Path("/tmp/snaps")
    assert captured["corpus_snapshot_endpoint_url"] == "http://sysml2-api:9000"


def test_deploy_py_ensures_postgres_indexes_around_import_and_seeds_ask_viewer_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deploy = _load_module("deploy_opt_test", DEPLOY_SCRIPT)
    source = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(source)
    main_fn = next(
        n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "main"
    )
    calls = [
        n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "?")
        for n in sorted(
            (n for n in ast.walk(main_fn) if isinstance(n, ast.Call)),
            key=lambda n: (n.lineno, n.col_offset),
        )
    ]
    tracked = [
        name
        for name in calls
        if name in {
            "stop_public_proxy",
            "ensure_postgres_indexes",
            "ask_viewer_snapshot_dir_from_docker",
            "import_baseline",
            "write_status",
        }
    ]
    # ensure_postgres_indexes must run BOTH before and after import_baseline,
    # while stop_public_proxy remains before everything that mutates the DB.
    assert tracked.count("ensure_postgres_indexes") == 2
    assert "ask_viewer_snapshot_dir_from_docker" in tracked
    first_idx = tracked.index("ensure_postgres_indexes")
    import_idx = tracked.index("import_baseline")
    second_idx = len(tracked) - 1 - tracked[::-1].index("ensure_postgres_indexes")
    assert tracked.index("stop_public_proxy") < first_idx < import_idx < second_idx < tracked.index("write_status")

    # Verify import_baseline passes --corpus-snapshot-dir and --corpus-snapshot-endpoint-url
    # when snapshot_dir is supplied, and omits them when snapshot_dir is None.
    snapshot_dir = tmp_path / "semantic-snapshots"
    snapshot_dir.mkdir()
    seen_cmd: list[str] = []
    elem_sources = {f"{i:032x}": "models/a.sysml" for i in range(10)}
    export_docs_full = {
        "schema": "de4sdv.export-documents/v1",
        "source_export_sha256": "e" * 64,
        "element_count": 10,
        "content_sha256": documents_digest(elem_sources, (), source_export_sha256="e" * 64),
        "documents": {"models/a.sysml": list(elem_sources)},
        "external_reference_uris": [],
        "external_references": [],
    }
    export_docs_summary = {
        "schema": "de4sdv.export-documents/v1",
        "source_export_sha256": "e" * 64,
        "element_count": 10,
        "content_sha256": export_docs_full["content_sha256"],
    }

    def fake_run(cmd, **_kwargs):
        seen_cmd.extend(cmd)
        artifacts = tmp_path / "artifacts" / "current"
        artifacts.mkdir(parents=True, exist_ok=True)
        binding = {
            "git_commit": "a" * 40,
            "sysml_project_id": "proj-1",
            "sysml_commit_id": "commit-1",
            "semantic_validation": "passed",
            "scope": "full-model",
            "semantic_authority": {"id": "sai-1"},
            "served_model": {
                "schema": "de4sdv.served-model/v1",
                "source_export_sha256": "e" * 64,
                "element_count": 10,
                "content_sha256": "sha256:" + "d" * 64,
            },
            "export_documents": export_docs_full,
        }
        report = {
            "source_export_sha256": "e" * 64,
            "element_count": 10,
            "internal_reference_count": 5,
            "source_document_count": 1,
            "kernel_binding_validation": {
                "passed": True,
                "summary": {"unresolved": 0, "ambiguous": 0},
            },
        }
        (artifacts / "de4sdv-full-model-binding.json").write_text(json.dumps(binding))
        (artifacts / "de4sdv-full-model-semantic-validation.json").write_text(json.dumps(report))
        (snapshot_dir / "commit-1.abc.json").write_text("{}")
        return SimpleNamespace()

    evidence = {
        "git_commit": "a" * 40,
        "export_path": tmp_path / "export.json",
        "export_sha256": "e" * 64,
        "semantic_authority": {"id": "sai-1"},
        "served_model": {
            "schema": "de4sdv.served-model/v1",
            "source_export_sha256": "e" * 64,
            "element_count": 10,
            "content_sha256": "sha256:" + "d" * 64,
        },
        "export_documents": export_docs_summary,
        "expected_element_count": 10,
        "expected_internal_reference_count": 5,
        "expected_source_document_count": 1,
    }
    monkeypatch.setattr(deploy.subprocess, "run", fake_run)
    monkeypatch.setattr(deploy, "wait_for_api", lambda *_a, **_k: None)
    monkeypatch.setattr(deploy, "api_base_url_from_docker", lambda: "http://172.18.0.3:9000")
    monkeypatch.setattr(deploy, "DEPLOY_DIR", tmp_path)

    deploy.import_baseline(tmp_path, evidence, snapshot_dir=snapshot_dir)
    assert "--corpus-snapshot-dir" in seen_cmd
    assert seen_cmd[seen_cmd.index("--corpus-snapshot-dir") + 1] == str(snapshot_dir)
    assert "--corpus-snapshot-endpoint-url" in seen_cmd
    assert seen_cmd[seen_cmd.index("--corpus-snapshot-endpoint-url") + 1] == "http://sysml2-api:9000"

    seen_cmd.clear()
    deploy.import_baseline(tmp_path, evidence, snapshot_dir=None)
    assert "--corpus-snapshot-dir" not in seen_cmd
    assert "--corpus-snapshot-endpoint-url" not in seen_cmd


def test_compose_postgres_configures_shm_and_ssd_memory_tuning() -> None:
    compose = yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))
    pg = compose["services"]["postgres"]
    assert pg["shm_size"] == "1g"
    cmd_text = " ".join(pg["command"])
    for setting in (
        "shared_buffers=1536MB",
        "effective_cache_size=6GB",
        "work_mem=32MB",
        "maintenance_work_mem=256MB",
        "random_page_cost=1.1",
        "max_wal_size=2GB",
    ):
        assert setting in cmd_text, setting


def test_privileged_ingestion_workflow_runs_postgres_fk_indexer_at_both_stages() -> None:
    wf = yaml.safe_load(INGESTION_WORKFLOW.read_text(encoding="utf-8"))
    steps = wf["jobs"]["ingest-and-validate"]["steps"]
    names = [s.get("name") for s in steps]
    core_step = "Ensure SysML API PostgreSQL FK indexes (core schema)"
    model_step = "Ensure SysML API PostgreSQL FK indexes (populated model tables)"
    assert names.index("Start pinned Systems Modeling API service") < names.index(core_step)
    assert names.index(core_step) < names.index("Import and validate exact API revision")
    assert names.index("Report runner disk after the import") < names.index(model_step)
    assert names.index(model_step) < names.index(
        "Import candidate transaction 1 into a distinct API project"
    )
    for step_name in (core_step, model_step):
        step = next(s for s in steps if s.get("name") == step_name)
        assert "scripts/ensure_sysml_api_postgres_indexes.py" in step["run"]

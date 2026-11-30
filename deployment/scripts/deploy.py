#!/usr/bin/env python3
"""Validated deployment of the DE4SDV full-model baseline.

Deployment model (ADR 0013, corrected by human review of PR #176):

    validated privileged Syside export for Git SHA X
        -> exact DE4SDV checkout at Git SHA X
        -> THIS deployment's fresh Systems Modeling API repository
        -> the existing DE4SDV validated import path (scripts/import_sysml_api_baseline.py)
        -> deployment-specific Project/Commit UUIDs (the deployment API
           repository generates its own identities; the privileged CI run's
           ephemeral UUIDs are NOT reused)
        -> deployment-specific RevisionBinding v2 + kernel/API binding validation
        -> public deployment-status tuple

Fail-closed stages:

1.  Bundle validation: the privileged evidence files must exist, agree on one
    Git SHA, be `passed`/`full-model` with a clean kernel binding summary,
    carry the model-built semantic-authority identity (binding v2; the
    authored-ontology binding v1 is refused), and the export bytes must hash to
    the digest recorded in the privileged semantic report.
2.  Exact Git checkout: the deployment repository HEAD must equal the bundle
    Git SHA and be clean (no stale files; the workflow creates a detached
    checkout at the exact SHA).
3.  Import: the exact validated export is imported into this deployment's
    API repository through the existing DE4SDV importer (no second parser).
    The importer fails closed on any lost element UUID or internal
    reference; kernel class mappings must resolve with 0 unresolved and
    0 ambiguous; only then is a deployment-specific binding written.
4.  Cross-check: the deployment import must preserve the immutable evidence
    the privileged run pinned (element count, internal reference count,
    export digest, semantic-authority identity, source-document count) and
    serve the same model: its binding records the same served-model content
    digest the privileged import's full-payload read-back recorded.
    Project/commit UUIDs are intentionally deployment-specific and are NOT
    compared against the privileged run's ephemeral UUIDs.
5.  Status + proxy: only after all of the above succeed is
    deployment-status.json written (including the served model, which the
    runtime and the post-deploy verification compare against) and the
    public proxy started.

Availability guarantee (honest wording): this is a single-host compose
stack without a blue/green switch. Bringing up postgres/API before the
import validation completes, and restarting the stack during redeploy,
causes a service interruption on that host. A failed deployment leaves the
stack in a well-defined state (new API containers + validated-or-empty DB,
proxy running only when a previous deployment validated); it does NOT
guarantee the previously served version stays untouched.

Usage (on the deployment host, as root):
  python3 deploy.py --bundle-dir /srv/de4sdv/artifacts/incoming \
                    --repo /srv/de4sdv/DE4SDV
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib import request as urlrequest
from urllib.error import URLError

DEPLOY_DIR = Path(os.environ.get("DEPLOY_DIR", "/srv/de4sdv"))
STATUS_DIR = DEPLOY_DIR / "status"
REQUIRED_FILES = (
    "de4sdv-full-model-export.json",
    "de4sdv-full-model-binding.json",
    "de4sdv-full-model-semantic-validation.json",
    "de4sdv-full-model-semantic-query-coverage.json",
    "de4sdv-semantic-mcp-validation.json",
)
API_IMPLEMENTATION_REVISION = "0af711b14bbcea7b240bb0a3a65817ae68302092"
ASK_VIEWER_CACHE_VOLUME = "de4sdv-sysml-api_ask_viewer_cache"
ASK_VIEWER_INTERNAL_API_URL = "http://sysml2-api:9000"


class DeployError(RuntimeError):
    """Fail-closed deployment guard."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DeployError(message)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(value, dict), f"{path.name} is not a JSON object")
    return value


SERVED_MODEL_SCHEMA = "de4sdv.served-model/v1"


def served_model_record(binding: dict[str, Any], label: str) -> dict[str, Any]:
    """The binding's served-model record (shape-checked; stdlib only)."""
    record = binding.get("served_model")
    require(isinstance(record, dict), f"{label} binding records no served model")
    content = str(record.get("content_sha256") or "")
    export = str(record.get("source_export_sha256") or "")
    count = record.get("element_count")
    require(
        set(record) == {"schema", "source_export_sha256", "element_count", "content_sha256"}
        and record.get("schema") == SERVED_MODEL_SCHEMA
        and len(export) == 64 and set(export) <= set("0123456789abcdef")
        and content.startswith("sha256:") and len(content) == 71
        and set(content[7:]) <= set("0123456789abcdef")
        and isinstance(count, int) and not isinstance(count, bool) and count > 0,
        f"{label} binding served model record is malformed: {record}",
    )
    return record


EXPORT_DOCUMENTS_SCHEMA = "de4sdv.export-documents/v1"
EXPORT_DOCUMENTS_KEYS = {"schema", "source_export_sha256", "element_count", "content_sha256", "documents",
                         "external_reference_uris", "external_references"}
#: The identity fields of the export-documents record, compared between bindings and published.
EXPORT_DOCUMENTS_IDENTITY = ("schema", "source_export_sha256", "element_count", "content_sha256")


def export_documents_record(binding: dict[str, Any], label: str) -> dict[str, Any]:
    """The identity of the binding's export-documents record (shape-checked; stdlib only). The runtime
    checks its content when the binding loads; here it must be the privileged import's."""
    record = binding.get("export_documents")
    require(isinstance(record, dict), f"{label} binding records no export documents")
    content = str(record.get("content_sha256") or "")
    export = str(record.get("source_export_sha256") or "")
    count = record.get("element_count")
    require(
        set(record) == EXPORT_DOCUMENTS_KEYS
        and record.get("schema") == EXPORT_DOCUMENTS_SCHEMA
        and len(export) == 64 and set(export) <= set("0123456789abcdef")
        and content.startswith("sha256:") and len(content) == 71
        and set(content[7:]) <= set("0123456789abcdef")
        and isinstance(count, int) and not isinstance(count, bool) and count > 0
        and isinstance(record.get("documents"), dict)
        and isinstance(record.get("external_reference_uris"), list)
        and isinstance(record.get("external_references"), list),
        f"{label} binding export documents record is malformed: "
        f"{ {key: record.get(key) for key in EXPORT_DOCUMENTS_IDENTITY} }",
    )
    return {key: record[key] for key in EXPORT_DOCUMENTS_IDENTITY}


def git_head(repo: Path) -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repo, text=True
    ).strip()


def validate_bundle(bundle_dir: Path) -> dict[str, Any]:
    """Validate the privileged evidence; deployment UUIDs are not required here."""
    for name in REQUIRED_FILES:
        path = bundle_dir / name
        require(path.is_file(), f"bundle missing {name}")

    export = bundle_dir / "de4sdv-full-model-export.json"
    binding = load_json(bundle_dir / "de4sdv-full-model-binding.json")
    report = load_json(bundle_dir / "de4sdv-full-model-semantic-validation.json")
    mcp = load_json(bundle_dir / "de4sdv-semantic-mcp-validation.json")

    require(
        binding.get("semantic_validation") == "passed",
        "binding semantic_validation is not passed",
    )
    require(binding.get("scope") == "full-model", "binding scope is not full-model")

    require(
        binding.get("schema") == "de4sdv.revision-binding/v2" and "ontology" not in binding,
        "binding is not a revision binding v2 (the authored-ontology binding v1 is retired)",
    )
    authority = binding.get("semantic_authority")
    require(isinstance(authority, dict), "binding carries no semantic authority identity")
    require(
        set(authority) == {"schema", "id", "layers"}
        and authority.get("schema") == "de4sdv.semantic-authority/v1"
        and isinstance(authority.get("id"), str)
        and authority["id"].startswith("sai-")
        and len(authority["id"]) == 36
        and isinstance(authority.get("layers"), list)
        and authority["layers"],
        "semantic authority identity must be exactly schema+id(sai-<32 hex>)+layers",
    )

    validation_report = report.get("kernel_binding_validation") or {}
    require(
        validation_report.get("passed") is True,
        "semantic validation report did not pass",
    )
    summary = validation_report.get("summary") or {}
    require(
        summary.get("unresolved") == 0 and summary.get("ambiguous") == 0,
        f"kernel binding summary is not clean: {summary}",
    )
    require(
        report.get("semantic_authority") == authority,
        "report semantic authority differs from the binding semantic authority",
    )
    require(
        report.get("git_commit") == binding.get("git_commit"),
        "report Git SHA differs from binding Git SHA",
    )

    recorded_digest = report.get("source_export_sha256")
    actual_digest = sha256_file(export)
    require(
        recorded_digest == actual_digest,
        f"export digest mismatch: report={recorded_digest} actual={actual_digest}",
    )
    served_model = served_model_record(binding, "privileged")
    require(
        served_model["source_export_sha256"] == actual_digest
        and served_model["element_count"] == report.get("element_count"),
        "privileged binding served model does not name the validated export "
        f"(export {actual_digest}, {report.get('element_count')} elements): {served_model}",
    )
    export_documents = export_documents_record(binding, "privileged")
    require(
        export_documents["source_export_sha256"] == actual_digest
        and export_documents["element_count"] == served_model["element_count"],
        "privileged binding export documents do not name the validated export "
        f"(export {actual_digest}, {served_model['element_count']} elements): {export_documents}",
    )

    require(
        mcp.get("read_only") is True and mcp.get("tool_count") == 7,
        "MCP validation artifact does not describe a clean seven-tool read-only run",
    )
    mcp_revision = mcp.get("revision", {})
    require(
        mcp_revision.get("git_commit") == binding["git_commit"]
        and mcp_revision.get("semantic_authority") == authority,
        "MCP validation Git/semantic-authority identity differs from the binding",
    )

    return {
        "git_commit": binding["git_commit"],
        "semantic_authority": authority,
        "export_path": export,
        "export_sha256": actual_digest,
        "expected_element_count": report.get("element_count"),
        "expected_internal_reference_count": report.get("internal_reference_count"),
        "expected_source_document_count": report.get("source_document_count"),
        "kernel_binding_summary": summary,
        "served_model": served_model,
        "export_documents": export_documents,
    }


def validate_repo_head(repo: Path, git_commit: str) -> None:
    require(repo.is_dir() and (repo / ".git").is_dir(), "deployment repo missing")
    head = git_head(repo)
    require(head == git_commit, f"repo HEAD {head} != bundle Git SHA {git_commit}")
    dirty = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo, text=True, capture_output=True
    ).stdout.strip()
    require(not dirty, f"deployment repo is dirty:\n{dirty}")


def compose(*args: str, repo: Path) -> None:
    env = dict(os.environ)
    env["DEPLOY_DIR"] = str(DEPLOY_DIR)
    # compose interpolates the WHOLE file for EVERY subcommand: the
    # ask-viewer service's required DE4SDV_APP_GIT_SHA must be present even
    # for commands that never touch the viewer (`stop caddy`, `up -d
    # --build postgres sysml2-api`). Live evidence 2026-09-17 (deploy run
    # 35238614605): the first `stop caddy` was refused with "required
    # variable DE4SDV_APP_GIT_SHA is missing a value" because only
    # recreate_ask_viewer provided it. The repository checkout is validated
    # at the bundle SHA before any compose call, so HEAD is the deployed
    # SHA.
    env["DE4SDV_APP_GIT_SHA"] = git_head(repo)
    subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(repo / "deployment" / "compose.yaml"),
            "--env-file",
            str(DEPLOY_DIR / "sysml2-api.env"),
            *args,
        ],
        cwd=repo,
        env=env,
        check=True,
    )


def recreate_ask_viewer(repo: Path, git_commit: str) -> None:
    """Recreate the ask-viewer container for the freshly deployed revision.

    The viewer serves a startup-cached site and grounding index; without a
    recreate it keeps serving the PREVIOUS revision after the checkout and
    binding underneath it were replaced (observed 2026-09-08: the container
    kept serving a 5-day-old revision, its grounding index resolved no
    element, and warmup crashed the worker mid-request). The compose file
    requires DE4SDV_APP_GIT_SHA (the entrypoint fails closed unless the
    mounted checkout HEAD matches it) and DE4SDV_ASK_ENV_FILE carries the
    ask-model credentials. ``main`` builds the image before the proxy
    stops, so this step only recreates the container from it.
    """
    env = dict(os.environ)
    env["DEPLOY_DIR"] = str(DEPLOY_DIR)
    env["DE4SDV_APP_GIT_SHA"] = git_commit
    env.setdefault(
        "DE4SDV_ASK_ENV_FILE", str(DEPLOY_DIR / "ask-viewer.env")
    )
    subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(repo / "deployment" / "compose.yaml"),
            "--env-file",
            str(DEPLOY_DIR / "sysml2-api.env"),
            "up",
            "-d",
            "--force-recreate",
            "ask-viewer",
        ],
        cwd=repo,
        env=env,
        check=True,
    )


def wait_for_ask_viewer(timeout_s: int = 300) -> None:
    """Poll the ask-viewer health endpoint until the container is healthy.

    The healthcheck exits the fail-closed startup path only after the
    runtime contract validated; a container stuck restarting means the
    deployment would serve a broken ask service, so the deployment fails.
    """
    deadline = time.monotonic() + timeout_s
    last_status: str | None = None
    while time.monotonic() < deadline:
        try:
            output = subprocess.check_output(
                [
                    "docker",
                    "inspect",
                    "-f",
                    "{{.State.Health.Status}}",
                    "de4sdv-sysml-api-ask-viewer-1",
                ],
                text=True,
            ).strip()
        except subprocess.CalledProcessError:
            output = "missing"
        last_status = output
        if output == "healthy":
            return
        time.sleep(5)
    raise DeployError(
        f"ask-viewer did not become healthy within {timeout_s}s "
        f"(last health: {last_status})"
    )


def stop_public_proxy(repo: Path) -> None:
    """Stop the public proxy BEFORE any import/mutation touches the stack.

    Redeploy failure mode being prevented: while postgres/API are rebuilt
    and the import runs, a still-running Caddy could serve a partially
    imported project while deployment-status.json still describes the
    previous baseline. The proxy only comes back after the new status file
    is published (see main's ordered sequence).
    """
    compose("stop", "caddy", repo=repo)


def api_host_header() -> str:
    """The Host header the API's AllowedHostsFilter accepts on direct calls.

    The production config allow-lists only ``localhost`` and the compose
    service names; a raw bridge-IP Host header is rejected with 400. Host
    traffic normally arrives through Caddy, which rewrites Host to
    ``sysml2-api:9000`` (``header_up Host {upstream_hostport}``); the
    deploy-time probe and importer bypass Caddy, so they must present the
    same accepted Host value themselves.
    """
    return "sysml2-api:9000"


def api_base_url_from_docker() -> str:
    """Resolve the API container's internal IP from the host.

    deploy.py runs on the deployment host, where the compose service name
    `sysml2-api` is not resolvable; only containers share that DNS. The
    compose network's bridge IPs are reachable from the host but not from
    the Internet (no published ports), so probing the container IP directly
    preserves the exposure boundary. Fails closed if the container is not
    running or has no address.
    """
    try:
        output = subprocess.check_output(
            [
                "docker",
                "inspect",
                "-f",
                "{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}",
                "sysml2-api",
            ],
            text=True,
        ).split()
    except subprocess.CalledProcessError:
        output = []
    require(bool(output), "sysml2-api container not found or has no network address")
    return f"http://{output[0]}:9000"


def wait_for_api(timeout_s: int = 240) -> None:
    """Poll the internal API until it answers /projects."""
    base_url = api_base_url_from_docker()
    deadline = time.monotonic() + timeout_s
    last_error: str | None = None
    while time.monotonic() < deadline:
        try:
            request = urlrequest.Request(
                f"{base_url}/projects",
                headers={"Host": api_host_header()},
            )
            with urlrequest.urlopen(request, timeout=10) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError) as exc:
            last_error = str(exc)
        time.sleep(5)
    raise DeployError(f"API did not become ready: {last_error}")


def ask_viewer_snapshot_dir_from_docker() -> Path | None:
    """Resolve the ask-viewer semantic snapshot directory on the host, if present.

    Returns ``None`` on a brand-new host where the named volume has not been
    created yet (or in unit tests without Docker); seeding is skipped cleanly
    and ask-viewer falls back to its normal API warm-up.
    """
    try:
        mountpoint = subprocess.check_output(
            [
                "docker",
                "volume",
                "inspect",
                "--format",
                "{{.Mountpoint}}",
                ASK_VIEWER_CACHE_VOLUME,
            ],
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return None
    if not mountpoint:
        return None
    base = Path(mountpoint)
    if not base.is_dir():
        return None
    snapshot_dir = base / "semantic-snapshots"
    if not snapshot_dir.exists():
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        try:
            base_stat = base.stat()
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                os.chown(snapshot_dir, base_stat.st_uid, base_stat.st_gid)
        except OSError:
            pass
    return snapshot_dir if snapshot_dir.is_dir() else None


def _align_snapshot_permissions(snapshot_dir: Path, commit_id: str) -> None:
    """Keep seeded snapshot files readable and owned by the ask-viewer cache UID."""
    if not commit_id or not snapshot_dir.is_dir():
        return
    try:
        dir_stat = snapshot_dir.stat()
    except OSError:
        return
    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    for path in snapshot_dir.glob(f"{commit_id}.*"):
        if not path.is_file():
            continue
        try:
            os.chmod(path, 0o644)
            if is_root:
                os.chown(path, dir_stat.st_uid, dir_stat.st_gid)
        except OSError:
            pass


def ensure_postgres_indexes(repo: Path) -> None:
    """Idempotently create missing PostgreSQL FK indexes for the SysML API schema."""
    env = dict(os.environ)
    env["DEPLOY_DIR"] = str(DEPLOY_DIR)
    env["DE4SDV_APP_GIT_SHA"] = git_head(repo)
    env.setdefault("DE4SDV_ASK_ENV_FILE", str(DEPLOY_DIR / "ask-viewer.env"))
    subprocess.run(
        [
            sys.executable,
            "scripts/ensure_sysml_api_postgres_indexes.py",
            "--compose-file",
            str(repo / "deployment" / "compose.yaml"),
            "--compose-env-file",
            str(DEPLOY_DIR / "sysml2-api.env"),
            "--repo",
            str(repo),
        ],
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        check=True,
    )


def import_baseline(
    repo: Path,
    evidence: dict[str, Any],
    *,
    snapshot_dir: Path | None = None,
) -> dict[str, Any]:
    """Run the existing DE4SDV validated import against this deployment's API.

    Reuses scripts/import_sysml_api_baseline.py (the privileged import path):
    it fails closed on lost element UUIDs / internal references, requires a
    clean kernel binding summary, and writes a deployment-specific
    full-model binding with the deployment repository's own Project/Commit
    UUIDs. A fresh empty API database is the expected first-deployment state.
    """
    api_url = api_base_url_from_docker()
    wait_for_api()
    artifacts = DEPLOY_DIR / "artifacts" / "current"
    binding_path = artifacts / "de4sdv-full-model-binding.json"
    report_path = artifacts / "de4sdv-full-model-semantic-validation.json"
    import_cmd = [
        sys.executable,
        "scripts/import_sysml_api_baseline.py",
        "--api-url",
        api_url,
        "--export",
        str(evidence["export_path"]),
        "--binding",
        str(binding_path),
        "--report",
        str(report_path),
        "--project-name",
        f"DE4SDV public API {evidence['git_commit'][:12]}",
        "--git-repository",
        "de4sdv/DE4SDV",
        # The importer calls the container by IP, bypassing Caddy's Host
        # rewrite; present the allow-listed Host directly (see
        # api_host_header) or Play's AllowedHostsFilter rejects every
        # request with 400.
        "--api-host-header",
        api_host_header(),
    ]
    if snapshot_dir is not None:
        # Seed ask-viewer's semantic snapshot cache directly from the verified
        # API read-back (bound to the internal service URL ask-viewer queries)
        # so warm-up completes in seconds instead of re-crawling the API.
        import_cmd.extend(
            [
                "--corpus-snapshot-dir",
                str(snapshot_dir),
                "--corpus-snapshot-endpoint-url",
                ASK_VIEWER_INTERNAL_API_URL,
            ]
        )
    subprocess.run(import_cmd, cwd=repo, check=True)
    binding = load_json(binding_path)
    if snapshot_dir is not None:
        _align_snapshot_permissions(snapshot_dir, str(binding.get("sysml_commit_id") or ""))
    deployment_report = load_json(report_path)

    require(
        binding.get("git_commit") == evidence["git_commit"],
        "deployment binding Git SHA differs from the bundle Git SHA",
    )
    require(
        binding.get("scope") == "full-model"
        and binding.get("semantic_validation") == "passed",
        "deployment binding is not a passed full-model binding",
    )
    require(
        binding.get("semantic_authority") == evidence["semantic_authority"],
        "deployment binding semantic authority differs from the privileged identity",
    )
    deployment_summary = (
        (deployment_report.get("kernel_binding_validation") or {}).get("summary") or {}
    )
    require(
        deployment_summary.get("unresolved") == 0
        and deployment_summary.get("ambiguous") == 0,
        f"deployment kernel binding summary is not clean: {deployment_summary}",
    )
    require(
        deployment_report.get("source_export_sha256") == evidence["export_sha256"],
        "deployment import consumed different export bytes than the validated bundle",
    )
    deployment_served = served_model_record(binding, "deployment")
    require(
        deployment_served == evidence["served_model"],
        "deployment served model differs from the privileged import's: "
        f"{deployment_served} != {evidence['served_model']}",
    )
    # The export documents the runtime reads over the API: the deployment's own import must record the
    # privileged import's, the record the release evidence checked against the export.
    deployment_documents = export_documents_record(binding, "deployment")
    require(
        deployment_documents == evidence["export_documents"],
        "deployment export documents differ from the privileged import's: "
        f"{deployment_documents} != {evidence['export_documents']}",
    )

    # Immutable evidence from the privileged run must hold for the deployment
    # import too. Project/commit UUIDs are deployment-specific by design and
    # are deliberately NOT compared with the privileged run's ephemeral IDs.
    require(
        evidence["expected_element_count"] is None
        or deployment_report.get("element_count") == evidence["expected_element_count"],
        "deployment element count differs from the privileged report",
    )
    require(
        evidence["expected_internal_reference_count"] is None
        or deployment_report.get("internal_reference_count")
        == evidence["expected_internal_reference_count"],
        "deployment internal reference count differs from the privileged report",
    )
    require(
        evidence["expected_source_document_count"] is None
        or deployment_report.get("source_document_count")
        == evidence["expected_source_document_count"],
        "deployment source document count differs from the privileged report",
    )

    return {
        "sysml_project_id": binding["sysml_project_id"],
        "sysml_commit_id": binding["sysml_commit_id"],
        "element_count": deployment_report.get("element_count"),
        "kernel_binding_summary": deployment_summary,
        "served_model": deployment_served,
        "export_documents": deployment_documents,
    }


def write_status(
    evidence: dict[str, Any], deployment: dict[str, Any]
) -> Path:
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    status = {
        "service": "DE4SDV Experimental Read-Only Systems Modeling API",
        "status": "experimental",
        "read_only": True,
        "api_implementation": {
            "repository": "https://github.com/Systems-Modeling/SysML-v2-API-Services",
            "revision": API_IMPLEMENTATION_REVISION,
        },
        "baseline": {
            "git_commit": evidence["git_commit"],
            # Deployment-specific API identities generated by THIS deployment's
            # repository during the validated import (not the privileged CI
            # run's ephemeral UUIDs).
            "sysml_project_id": deployment["sysml_project_id"],
            "sysml_commit_id": deployment["sysml_commit_id"],
            "semantic_authority": evidence["semantic_authority"],
            "export_sha256": evidence["export_sha256"],
            "element_count": deployment["element_count"],
            "kernel_binding_summary": deployment["kernel_binding_summary"],
            # The validated export this deployment serves; the runtime refuses
            # any other corpus and the post-deploy verification compares it.
            "served_model": deployment["served_model"],
            # The export documents the binding records; the viewer reports them and the post-deploy
            # verification and the monitor compare them.
            "export_documents": deployment["export_documents"],
        },
        "deployed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    target = STATUS_DIR / "deployment-status.json"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-dir", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=DEPLOY_DIR / "DE4SDV")
    args = parser.parse_args()

    try:
        evidence = validate_bundle(args.bundle_dir)
        print(f"bundle valid for Git {evidence['git_commit'][:12]}")

        validate_repo_head(args.repo, evidence["git_commit"])
        print("exact Git checkout verified at the bundle SHA")

        # Build the Ask viewer image from this checkout before anything on
        # the host changes: a failed build (registry or network outage)
        # refuses the deploy while the previous stack still serves.
        # `build ask-viewer` builds that service only; `up --build` would
        # also rebuild its depends_on chain (the API image) after the import.
        compose("build", "ask-viewer", repo=args.repo)
        print("ask-viewer image built for the deployed revision")

        # Fail-closed redeploy sequence: the public proxy is stopped FIRST
        # and only started again after the new deployment-status.json has
        # been published. If any stage below fails, Caddy stays down and no
        # partially validated baseline is publicly reachable.
        stop_public_proxy(args.repo)
        print("public proxy stopped for the import window")

        compose("up", "-d", "--build", "postgres", "sysml2-api", repo=args.repo)
        wait_for_api()
        ensure_postgres_indexes(args.repo)
        print("API repository is up and PostgreSQL FK indexes ensured; importing the validated export")
        deployment = import_baseline(
            args.repo,
            evidence,
            snapshot_dir=ask_viewer_snapshot_dir_from_docker(),
        )
        # Index any newly populated SysML metaclass join tables introduced by
        # this commit before public verification and live traffic start.
        ensure_postgres_indexes(args.repo)
        print(
            "deployment import validated: project "
            f"{deployment['sysml_project_id']} commit {deployment['sysml_commit_id']}"
        )

        status_path = write_status(evidence, deployment)
        print(f"deployment-status written to {status_path}")

        # The ask-viewer must be recreated for THIS revision before the
        # proxy returns: it serves a startup-cached site and grounding
        # index, so a surviving container would publicly serve the previous
        # revision and refuse every ask (observed defect). The recreate is
        # fail-closed: an unhealthy ask service fails the deployment while
        # the proxy is still down.
        recreate_ask_viewer(args.repo, evidence["git_commit"])
        wait_for_ask_viewer()
        print("ask-viewer recreated and healthy for the deployed revision")

        compose("up", "-d", "caddy", repo=args.repo)
        print("public proxy is up; deployment complete")
        return 0
    except (DeployError, subprocess.CalledProcessError) as exc:
        print(f"DEPLOYMENT REFUSED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

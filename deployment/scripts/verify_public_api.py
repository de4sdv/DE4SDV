#!/usr/bin/env python3
"""External verification for the DE4SDV Experimental Read-Only API.

Proves, from OUTSIDE the server, that:
  - HTTPS works with a valid certificate;
  - GET/HEAD work and OPTIONS is answered;
  - the proxy enforces a strict method allowlist: POST/PUT/PATCH/DELETE AND
    at least one otherwise-unlisted nonstandard method are rejected 405;
  - the machine-readable deployment-status document is present and honest;
  - the deployment-specific project/commit from the status tuple is served;
  - the known element reqCommandEmergencyBraking is retrievable by its API
    UUID through the standard element path;
  - full-model pagination exceeds 50,000 elements; each element page has its
    own read limit (``--page-timeout``), and the report records the slowest
    page against it;
  - the Ask viewer serves the deployment: its startup check passed, it
    serves the ``sai-`` semantic authority and the served model the status
    document records, and its warm-up reached ``ready`` (its corpus passed the
    served-model check). Nothing is declared by the operator; ``invalid``
    always fails.

Exits nonzero on any failure. A transport failure (a timeout, a reset
connection) is a fail verdict like any other and is written to ``--json``.
Read-only: the script never sends a mutation payload beyond the method probes
(which carry no body and must be rejected).

Usage:
  python3 verify_public_api.py \
      [--base-url https://sysml-api.de4sdv.org] [--ask-url https://viewer.de4sdv.org] \
      [--json OUT.json] [--skip-full-pagination] [--semantic-ready-timeout SECONDS] \
      [--page-timeout SECONDS]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib import request as urlrequest
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semantic_authority_check import (  # noqa: E402
    AuthorityCheckError,
    check_served_authority,
    deployment_expectation,
)

KNOWN_ELEMENT_NAME = "reqCommandEmergencyBraking"
DEFAULT_ASK_URL = "https://viewer.de4sdv.org"
MUTATION_METHODS = ("POST", "PUT", "PATCH", "DELETE")
# A deliberately nonstandard/extension method: if the proxy used a deny-list,
# an unknown verb like this could slip through to the upstream API.
NONSTANDARD_METHOD = "BREW"
PAGINATION_PAGE_SIZE = 5_000
MAX_PAGINATION_PAGES = 1_000
# Read limit for one element page. The generic request limit of fetch() is
# too short for a full page: at 123,361 elements (2026-11-15) a 5,000-element
# page took 58-62 s, and the time grows with the page size.
PAGE_READ_TIMEOUT_SECONDS = 300.0
# Bounded wait when /api/feature-model.json or /api/increments.json answers
# 503 {"status": "warming"} because a concurrent request is already running
# the ~15 s first-time CPU projection for this revision.
PROJECTION_WARMING_TIMEOUT_SECONDS = 120.0
PROJECTION_WARMING_POLL_INTERVAL_SECONDS = 2.0


class VerificationError(RuntimeError):
    pass


class _ProjectionWarmingError(VerificationError):
    """503 with {"status": "warming"} while another request builds a projection."""

    def __init__(self, url: str, detail: str = "") -> None:
        self.url = url
        self.detail = detail
        super().__init__(f"{url} returned 503")


def _same_origin(link: str, base_url: str) -> str:
    """Reconnect server-generated pagination links to the configured origin.

    The API builds absolute next-links from the request Host header, which
    Caddy rewrites to the container-internal name (sysml2-api:9000). A
    public client cannot resolve that name; the service is whatever
    base_url is. Keep the linked path+query, swap the origin.
    """
    linked = urlsplit(link)
    configured = urlsplit(base_url)
    if (linked.scheme, linked.netloc) == (configured.scheme, configured.netloc):
        return link
    return urlunsplit(
        (configured.scheme, configured.netloc, linked.path, linked.query, "")
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


def fetch(url: str, *, method: str = "GET", timeout: float = 60):
    request = urlrequest.Request(url, method=method)
    try:
        with urlrequest.urlopen(request, timeout=timeout) as response:
            body = response.read()
            return response.status, dict(response.headers), body
    except HTTPError as exc:
        return exc.code, dict(exc.headers or {}), exc.read()


def fetch_json(url: str, **kwargs) -> Any:
    status, _headers, body = fetch(url, **kwargs)
    if status == 503:
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = None
        if isinstance(payload, dict) and payload.get("status") == "warming":
            raise _ProjectionWarmingError(url, str(payload.get("detail") or ""))
    require(status == 200, f"{url} returned {status}")
    return json.loads(body.decode("utf-8"))


def fetch_projection_json(
    url: str,
    *,
    timeout: float = 180.0,
    warming_timeout_seconds: float = PROJECTION_WARMING_TIMEOUT_SECONDS,
    poll_interval_seconds: float = PROJECTION_WARMING_POLL_INTERVAL_SECONDS,
) -> Any:
    """Fetch a lazy-projected viewer endpoint, retrying ONLY 503 warming.

    ``serve.py`` projects each revision on one request and returns
    ``503 {"status": "warming"}`` to concurrent requests instead of queueing
    behind the ~15 s CPU build. Any other status (including
    ``503 {"status": "error"}`` or non-JSON 503) fails closed immediately.
    """
    deadline = time.monotonic() + warming_timeout_seconds
    while True:
        try:
            return fetch_json(url, timeout=timeout)
        except _ProjectionWarmingError as exc:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                detail = exc.detail or "projection remained warming"
                raise VerificationError(
                    f"{url} remained 503 warming past {warming_timeout_seconds:.0f}s ({detail})"
                ) from exc
            time.sleep(min(poll_interval_seconds, remaining))


def check_tls(
    base_url: str, *, attempts: int = 12, delay_seconds: float = 5.0
) -> None:
    """Wait for the public TLS endpoint after the proxy has started.

    Caddy can bind 443 before its first TLS handshake is ready. The deployment
    starts Caddy immediately before this verifier, so retry only this readiness
    boundary while retaining normal certificate validation.
    """
    require(base_url.startswith("https://"), "base URL must be HTTPS")
    require(attempts > 0, "TLS readiness attempts must be positive")
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            status, _headers, _body = fetch(f"{base_url.rstrip('/')}/", timeout=30)
            require(
                status in (200, 404),
                f"TLS handshake/first response failed: {status}",
            )
            return
        except (URLError, VerificationError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(delay_seconds)
    raise VerificationError(
        f"TLS endpoint not ready after {attempts} attempts: {last_error}"
    ) from last_error


def check_method_allowlist(base_url: str) -> dict[str, int]:
    """Positive allowlist contract: only GET/HEAD/OPTIONS may pass."""
    verdicts: dict[str, int] = {}
    for method in (*MUTATION_METHODS, NONSTANDARD_METHOD):
        status, _headers, _body = fetch(f"{base_url}/projects", method=method)
        require(status == 405, f"{method} was not rejected 405 by the proxy (HTTP {status})")
        verdicts[method] = status
    for method in ("GET", "HEAD", "OPTIONS"):
        status, _headers, _body = fetch(f"{base_url}/projects", method=method)
        require(status < 500, f"allowed method {method} answered {status}")
        verdicts[method] = status
    return verdicts


_LOWER_HEX = frozenset("0123456789abcdef")


def _is_lower_hex(value: Any, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and set(value) <= _LOWER_HEX


def _check_semantic_authority_identity(authority: Any) -> None:
    """Status identity: exactly schema + id (sai-<32 hex>) + layers.

    The same shape deploy.validate_bundle requires of the binding.
    """
    require(
        isinstance(authority, dict)
        and set(authority) == {"schema", "id", "layers"}
        and authority.get("schema") == "de4sdv.semantic-authority/v1"
        and isinstance(authority.get("id"), str)
        and authority["id"].startswith("sai-")
        and _is_lower_hex(authority["id"][4:], 32)
        and isinstance(authority.get("layers"), list)
        and bool(authority["layers"]),
        "status document baseline.semantic_authority must be exactly "
        "schema(de4sdv.semantic-authority/v1) + id(sai-<32 hex>) + non-empty layers",
    )


def check_status_payload(status_doc: dict[str, Any]) -> dict[str, Any]:
    """Validate a deployment-status document (semantic authority + served model)."""
    require(status_doc.get("read_only") is True, "status document does not declare read-only")
    require(
        status_doc.get("service") == "DE4SDV Experimental Read-Only Systems Modeling API",
        "status document has the wrong service label",
    )
    baseline = status_doc.get("baseline") or {}
    for field in ("git_commit", "sysml_project_id", "sysml_commit_id", "semantic_authority",
                  "served_model", "export_documents"):
        require(field in baseline, f"status document baseline missing {field}")
    _check_semantic_authority_identity(baseline["semantic_authority"])
    try:
        deployment_expectation(status_doc, require_served_model=True, require_export_documents=True)
    except AuthorityCheckError as exc:
        raise VerificationError(str(exc)) from exc
    text = json.dumps(status_doc)
    require("password" not in text.lower(), "status document may contain a secret")
    return status_doc


def check_status_document(base_url: str) -> dict[str, Any]:
    return check_status_payload(fetch_json(f"{base_url}/deployment-status.json"))


def check_ask_semantic_authority(
    ask_status: dict[str, Any], *, status_doc: dict[str, Any], require_built: bool = True,
) -> dict[str, Any]:
    """The deploy is not green unless the Ask viewer serves the deployment.

    The expectation comes from the status document this deploy wrote: the
    ``sai-`` semantic authority and the served model. ``invalid`` (a refused
    startup) always fails. A failure here marks the run red; it does NOT roll
    back the API (the stack swap has already happened).
    """
    try:
        expectation = deployment_expectation(status_doc, require_served_model=True,
                                             require_export_documents=True)
        return check_served_authority(ask_status, expectation, require_built=require_built)
    except AuthorityCheckError as exc:
        raise VerificationError(f"Ask semantic authority: {exc}") from exc


def wait_for_ask_semantic_runtime(
    ask_url: str, status_doc: dict[str, Any], *, ready: bool, timeout_seconds: float,
    delay_seconds: float = 10.0,
) -> dict[str, Any]:
    """Poll /ask-status.json until the runtime is built (``ready``: warm-up done).

    Stops at once on a refused startup, a failed served-model check or a
    failed warm-up; otherwise checks the last observation at the deadline.
    """
    deadline = time.monotonic() + timeout_seconds
    while True:
        ask_status = fetch_ask_status(ask_url)
        block = ask_status.get("semantic_authority") or {}
        warmup = (ask_status.get("semantic_warmup") or {}).get("status")
        fatal = (block.get("kind") == "invalid" or warmup == "error"
                 or str(block.get("served_model_check") or "").startswith("failed"))
        built = bool(block.get("semantic_authority_id"))
        done = built and (not ready or (warmup == "ready"
                                        and block.get("served_model_check") == "passed"))
        if fatal or done or time.monotonic() >= deadline:
            checked = check_ask_semantic_authority(ask_status, status_doc=status_doc)
            if warmup == "error":
                raise VerificationError("Ask semantic warm-up failed (see /ask-status.json)")
            if not done:
                raise VerificationError(
                    f"Ask semantic warm-up not ready after {timeout_seconds:.0f}s "
                    f"(warm-up {warmup!r}, served-model check "
                    f"{block.get('served_model_check')!r})")
            return checked
        time.sleep(delay_seconds)


def fetch_ask_status(ask_url: str, attempts: int = 12, delay_seconds: float = 5.0) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return fetch_json(f"{ask_url.rstrip('/')}/ask-status.json")
        except (URLError, VerificationError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(delay_seconds)
    raise VerificationError(
        f"Ask status not reachable after {attempts} attempts: {last_error}"
    ) from last_error


def check_model(base_url: str, status_doc: dict[str, Any]) -> dict[str, Any]:
    baseline = status_doc["baseline"]
    project_id = baseline["sysml_project_id"]
    commit_id = baseline["sysml_commit_id"]

    projects = fetch_json(f"{base_url}/projects")
    require(isinstance(projects, list) and projects, "/projects returned nothing")
    matching = [p for p in projects if p.get("@id") == project_id]
    require(len(matching) == 1, "deployment-status project not served by the API")

    commit = fetch_json(f"{base_url}/projects/{project_id}/commits/{commit_id}")
    require(commit.get("@id") == commit_id, "deployment-status commit not served")

    elements_url = f"{base_url}/projects/{project_id}/commits/{commit_id}/elements"
    page1 = fetch_json(elements_url)
    require(isinstance(page1, list) and len(page1) > 0, "element page 1 is empty")

    result: dict[str, Any] = {"project": project_id, "commit": commit_id}
    return result


def check_pagination_and_known_element(
    base_url: str,
    project_id: str,
    commit_id: str,
    *,
    page_timeout: float = PAGE_READ_TIMEOUT_SECONDS,
    page_seconds: list[float] | None = None,
) -> int:
    """Follow rel=next Link headers; prove pagination and the known element.

    Each element page is read with ``page_timeout``; a page that does not
    answer in time fails with its number and the limit. ``page_seconds``,
    when given, receives the time of every page.
    """
    url: str | None = (
        f"{base_url}/projects/{project_id}/commits/{commit_id}/elements"
        f"?page%5Bsize%5D={PAGINATION_PAGE_SIZE}"
    )
    total = 0
    pages = 0
    known_id: str | None = None
    seen_urls: set[str] = set()
    while url:
        require(url not in seen_urls, f"pagination cycle detected at {url}")
        require(
            pages < MAX_PAGINATION_PAGES,
            f"pagination exceeded {MAX_PAGINATION_PAGES} pages",
        )
        seen_urls.add(url)
        started = time.monotonic()
        try:
            status, headers, body = fetch(url, timeout=page_timeout)
        except TimeoutError as exc:
            raise VerificationError(
                f"page {pages + 1} of the full pagination did not answer within "
                f"{page_timeout:.0f}s: {url}"
            ) from exc
        if page_seconds is not None:
            page_seconds.append(time.monotonic() - started)
        require(status == 200, f"{url} returned {status}")
        elements = json.loads(body.decode("utf-8"))
        require(isinstance(elements, list), f"{url} did not return a list")
        total += len(elements)
        pages += 1
        if known_id is None:
            for element in elements:
                if element.get("declaredName") == KNOWN_ELEMENT_NAME:
                    known_id = element["@id"]
                    break
        link = headers.get("Link") or headers.get("link")
        url = None
        if link and 'rel="next"' in link:
            start = link.index("<") + 1
            end = link.index(">")
            url = _same_origin(link[start:end], base_url)
    require(pages > 1, "expected multi-page pagination for the full model")
    require(total > 50000, f"full model pagination found only {total} elements")
    require(known_id is not None, f"{KNOWN_ELEMENT_NAME} not found while paging")
    element = fetch_json(
        f"{base_url}/projects/{project_id}/commits/{commit_id}/elements/{known_id}"
    )
    require(element.get("declaredName") == KNOWN_ELEMENT_NAME, "known element mismatch")
    return total


def check_feature_configurator(ask_url: str, status_doc: dict[str, Any]) -> dict[str, Any]:
    """The viewer serves the page and projects the deployed model revision."""
    ask_url = ask_url.rstrip("/")
    status, _headers, page = fetch(f"{ask_url}/feature-configurator.html", timeout=60)
    require(status == 200, f"Feature Configurator page returned {status}")
    require(b"FEATURE CONFIGURATOR" in page, "Feature Configurator page is missing")
    data = fetch_projection_json(f"{ask_url}/api/feature-model.json", timeout=180)
    require(isinstance(data, dict), "Feature Configurator data is not a JSON object")
    source = data.get("source")
    baseline = status_doc.get("baseline") or {}
    require(isinstance(source, dict), "Feature Configurator data has no source record")
    require(
        source.get("git_commit") == baseline.get("git_commit"),
        "Feature Configurator data is not the deployed model revision",
    )
    feature_model = data.get("feature_model")
    require(isinstance(feature_model, dict),
            "Feature Configurator data has no feature model")
    tree = feature_model.get("tree")
    require(
        isinstance(tree, dict) and tree.get("short_name") == "PL-DE4SDV",
        "Feature Configurator data is not the SDV product-line feature model",
    )
    features = feature_model.get("features")
    require(
        isinstance(features, list) and bool(features),
        "Feature Configurator data has no features",
    )
    configurations = feature_model.get("configurations") or []
    return {
        "git_commit": source["git_commit"],
        "features": len(features),
        "configurations": len(configurations),
    }


def check_increments(ask_url: str, status_doc: dict[str, Any]) -> dict[str, Any]:
    """The viewer serves the Increments page and projects the deployed revision."""
    ask_url = ask_url.rstrip("/")
    status, _headers, page = fetch(f"{ask_url}/increments.html", timeout=60)
    require(status == 200, f"Increments page returned {status}")
    require(b"DE4SDV INCREMENTS" in page, "Increments page marker is missing")
    data = fetch_projection_json(f"{ask_url}/api/increments.json", timeout=180)
    require(isinstance(data, dict), "Increments data is not a JSON object")
    source = data.get("source")
    baseline = status_doc.get("baseline") or {}
    require(isinstance(source, dict), "Increments data has no source record")
    require(
        source.get("git_commit") == baseline.get("git_commit"),
        "Increments data is not the deployed model revision",
    )
    increments = data.get("increments")
    require(
        isinstance(increments, list) and bool(increments),
        "Increments data has no declared increments",
    )
    summary = data.get("summary") or {}
    return {
        "git_commit": source["git_commit"],
        "increments": len(increments),
        "baselined": int(summary.get("baselined_count") or 0),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="https://sysml-api.de4sdv.org")
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--skip-full-pagination", action="store_true")
    parser.add_argument("--ask-url", default=DEFAULT_ASK_URL)
    parser.add_argument(
        "--semantic-ready-timeout", type=float, default=1800.0,
        help="seconds to wait for the Ask semantic warm-up (the first full corpus "
             "load and its served-model check; about 10-11 minutes measured)",
    )
    parser.add_argument(
        "--page-timeout", type=float, default=PAGE_READ_TIMEOUT_SECONDS,
        help="seconds one element page of the full pagination may take "
             "(default %(default)s; a 5,000-element page took 58-62 s at "
             "123,361 elements)",
    )
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    report: dict[str, Any] = {
        "base_url": base,
        "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    try:
        check_tls(base)
        report["https"] = True

        report["method_allowlist"] = check_method_allowlist(base)

        status_doc = check_status_document(base)
        report["status_document"] = status_doc

        model = check_model(base, status_doc)
        report["model"] = model

        # The runtime is built seconds after start (the startup check); the
        # warm-up (full corpus load + served-model check) runs while the
        # pagination check below pages the public API.
        report["ask_semantic_authority"] = wait_for_ask_semantic_runtime(
            args.ask_url, status_doc, ready=False, timeout_seconds=300.0)

        if not args.skip_full_pagination:
            page_seconds: list[float] = []
            total = check_pagination_and_known_element(
                base, model["project"], model["commit"],
                page_timeout=args.page_timeout, page_seconds=page_seconds)
            report["paginated_elements"] = total
            slowest = max(page_seconds)
            report["pagination"] = {
                "pages": len(page_seconds),
                "page_size": PAGINATION_PAGE_SIZE,
                "page_read_timeout_seconds": args.page_timeout,
                "slowest_page_seconds": round(slowest, 1),
                "total_seconds": round(sum(page_seconds), 1),
            }
            if slowest > args.page_timeout / 2:
                print(
                    f"WARNING: the slowest element page took {slowest:.0f}s, more than "
                    f"half of the {args.page_timeout:.0f}s page limit",
                    file=sys.stderr,
                )

        report["ask_semantic_ready"] = wait_for_ask_semantic_runtime(
            args.ask_url, status_doc, ready=True, timeout_seconds=args.semantic_ready_timeout)
        report["feature_configurator"] = check_feature_configurator(
            args.ask_url, status_doc)
        report["increments"] = check_increments(
            args.ask_url, status_doc)

        report["verdict"] = "pass"
    # OSError covers URLError, TimeoutError and reset connections;
    # HTTPException covers a broken HTTP response. Each is a fail verdict.
    except (VerificationError, OSError, HTTPException, json.JSONDecodeError) as exc:
        report["verdict"] = "fail"
        report["error"] = str(exc)
        if args.json:
            args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"VERIFICATION FAILED: {exc}", file=sys.stderr)
        return 1

    if args.json:
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

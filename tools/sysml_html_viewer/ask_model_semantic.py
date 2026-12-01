"""API-derived method context for the viewer ask-model capability.

Derives requirement-subject (and, where mapped, verification) relations
from the **deployed SysML v2 API** through the repository's semantic
runtime — model-authority predicates, revision-binding enforced,
UUID-addressed — instead of re-deriving them from source text.

Grounding contract (unchanged): every relation listed exists in the
bound API revision; answers stay grounded on the deployed baseline, not
the working tree.

Cold-load policy (visitors never wait):
  The full-model retrieval over the public API costs minutes per fresh
  process. A persistent per-revision disk snapshot (checksum-verified,
  identity-bound to the runtime contract) plus a background warmup at
  boot remove that wait from the request path:

  - server boot: start_warmup() loads the corpus from the snapshot when
    present (seconds) or starts the network load in a background thread;
  - while warming, /ask serves the regex path immediately, labeled
    "regex:warming" — it never blocks on the cold load;
  - the snapshot is only trusted AFTER the runtime's startup check passes
    (exact commit, clean tree, semantic-authority identity, served-model
    record), only when its recorded identity matches the binding exactly, and
    only when its content is the validated export the binding records (any
    other snapshot is a miss).

Fallback ladder (explicit, never silent about which path produced the
answer's evidence):
  "api" | "api:no-match" | "api:empty" | "regex" | "regex:warming" |
  "regex:warmup-failed" | "regex:fallback:<Error>"
The /ask handler (serve.py) adds "regex:fallback:retired-identity" (a retired
or refused identity was asked of the contract: a code defect, logged
distinctly) and "regex:fallback:exception:<Error>" for any other failure.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SEMANTIC_RUNTIME = None
_SEMANTIC_ERROR: str | None = None
#: Provenance of the authority selection the running service was built
#: under (captured at build time; exposed through /ask-status.json).
_AUTHORITY_SELECTION: dict | None = None
# short-lived memo: element UUID -> method-context dict
_SEMANTIC_CTX_CACHE: dict[str, dict] = {}

# cold-load coordination + warmup state (one cold load per process, ever;
# /ask never blocks on it — see build_method_context_api)
_COLD_LOCK = threading.Lock()
_WARM_STATE: dict = {"status": "idle", "error": None}
# v3: keyed by the served semantic authority (sai-) and checked against the
# binding's served-model record — a snapshot produced under one authority or
# for another served model never loads (a mismatch is a miss, never
# reinterpretation).
_SNAPSHOT_FORMAT = 3


def warm_status() -> dict:
    status = dict(_WARM_STATE)
    service = _SEMANTIC_RUNTIME
    if service is not None:
        status["semantic_authority_id"] = str(
            getattr(service, "semantic_authority_id", "") or ""
        )
    return status


def warmed_corpus() -> tuple[Any, list[dict]] | None:
    """The warmed API corpus and its deployment service, or None while warming.

    Read-only projections (the Feature Configurator) share the one corpus the
    semantic runtime already loaded from the API: no second retrieval, no
    second model copy. ``None`` means the background load is still running;
    a failed warm-up raises with its recorded error instead of starting a
    competing load.
    """
    if not semantic_enabled():
        raise RuntimeError("semantic API mode is disabled (NOUS_ASK_SEMANTIC)")
    state = _WARM_STATE["status"]
    if state == "error":
        raise RuntimeError(_WARM_STATE.get("error") or "semantic warm-up failed")
    if state != "ready":
        start_warmup()
        return None
    service = _runtime()
    return service, _load_elements_with_snapshot(service)


def semantic_authority_status() -> dict:
    """Deployment provenance: the semantic authority this viewer serves.

    Always available (even before warmup or after a fail-closed startup).
    Before the runtime is built it reports ``state: starting``; once the
    startup check passed, its report (commit, ``sai-`` identity, served
    model); a refused startup reports ``kind: invalid`` with the error.
    Semantic answers are refused in that state (the explicitly labeled regex
    path never consults semantic authority).
    """
    if _AUTHORITY_SELECTION is not None:
        block = dict(_AUTHORITY_SELECTION)
    elif _SEMANTIC_ERROR is not None:
        block = {
            "kind": "invalid",
            "error": _SEMANTIC_ERROR,
            "note": (
                "the semantic runtime refused to start; semantic answers are "
                "refused (no fallback to another authority)"
            ),
        }
    else:
        block = {"kind": "model", "state": "starting"}
    service = _SEMANTIC_RUNTIME
    if service is not None:
        block["semantic_authority_id"] = str(
            getattr(service, "semantic_authority_id", "") or ""
        )
        status = getattr(service, "authority_status", None)
        if callable(status):
            block["served_model_check"] = status().get("served_model_check")
    return block


def semantic_enabled() -> bool:
    return os.environ.get("NOUS_ASK_SEMANTIC", "").strip() not in ("", "0", "false")


def _runtime():
    """Build the semantic runtime once per process (fail-closed contract).

    The runtime starts from the mounted checkout, the deployment binding and
    the deployed API, after the one startup check (exact commit, clean tree,
    the same ``sai-`` identity recomputed from the checkout, a binding that
    records the served model). A refused check raises here — the viewer
    serves NO semantic answers in that state; the failure is surfaced through
    ``semantic_authority_status()`` and ``warm_status()``.
    """
    global _SEMANTIC_RUNTIME, _SEMANTIC_ERROR, _AUTHORITY_SELECTION
    if _SEMANTIC_RUNTIME is not None:
        return _SEMANTIC_RUNTIME
    if _SEMANTIC_ERROR is not None:
        raise RuntimeError(_SEMANTIC_ERROR)

    api_url = os.environ.get("DE4SDV_SYSML_API_URL",
                             "https://sysml-api.de4sdv.org")
    binding = os.environ.get(
        "DE4SDV_REVISION_BINDING",
        str(Path.home() / ".hermes/de4sdv-semantic/binding.json"),
    )
    expected = os.environ.get("DE4SDV_EXPECTED_GIT_SHA", "")
    missing = [n for n, v in (
        ("DE4SDV_EXPECTED_GIT_SHA", expected),
    ) if not v]
    if missing:
        _SEMANTIC_ERROR = (
            "semantic runtime contract incomplete: missing " + ", ".join(missing)
        )
        raise RuntimeError(_SEMANTIC_ERROR)
    try:
        from de4sdv.semantic.deployment_runtime import build_deployment_runtime

        repo_root = Path(os.environ.get(
            "DE4SDV_REPO_ROOT", str(Path(__file__).resolve().parents[2])))
        _SEMANTIC_RUNTIME = build_deployment_runtime(
            repo_root,
            api_url=api_url,
            binding_path=Path(binding),
            expected_git_revision=expected,
            # The deployed application revision (the entrypoint already
            # proved it descends from the model revision without drift).
            application_revision=os.environ.get("DE4SDV_APP_GIT_SHA") or None,
            api_timeout=float(os.environ.get("DE4SDV_API_TIMEOUT", "900")),
        )
        _AUTHORITY_SELECTION = _SEMANTIC_RUNTIME.authority_status()
    except Exception as exc:  # noqa: BLE001 — fail-closed, error kept
        _SEMANTIC_ERROR = f"semantic runtime unavailable: {exc}"
        raise RuntimeError(_SEMANTIC_ERROR) from exc
    return _SEMANTIC_RUNTIME


# ---- per-revision disk snapshot of the API element corpus -----------------
# Only the network retrieval is replaced; binding/semantic-authority enforcement
# still runs on every call and the snapshot identity must match the
# binding exactly. Snapshots live outside the repo (default ~/.cache).

def _snapshot_dir() -> Path:
    d = Path(os.environ.get(
        "DE4SDV_SEMANTIC_SNAPSHOT_DIR",
        str(Path.home() / ".cache" / "de4sdv" / "semantic-snapshots"),
    ))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _authority_component(service) -> str:
    """Stable filename component for the explicit semantic authority id."""
    authority = str(getattr(service, "semantic_authority_id", "") or "unknown")
    return hashlib.sha256(authority.encode("utf-8")).hexdigest()[:12]


def _snapshot_identity(service) -> dict:
    return {
        "format": _SNAPSHOT_FORMAT,
        "semantic_authority_id": str(
            getattr(service, "semantic_authority_id", "") or ""
        ),
        "git_commit": str(service.binding.git_commit),
        "sysml_project_id": str(service.binding.sysml_project_id),
        "sysml_commit_id": str(service.binding.sysml_commit_id),
    }


def _snapshot_path(service) -> Path:
    return _snapshot_dir() / (
        f"{service.binding.sysml_commit_id}.{_authority_component(service)}.json"
    )


def _supports_v4_corpus_cache(service) -> bool:
    """True when ``service`` carries the full deployment runtime surface for v4 snapshots."""
    binding = getattr(service, "binding", None)
    client = getattr(getattr(service, "repository", None), "client", None)
    base_url = getattr(client, "base_url", None)
    return (
        binding is not None
        and callable(getattr(binding, "to_dict", None))
        and isinstance(base_url, str)
        and bool(base_url)
    )


def _snapshot_write(service, elements: list[dict]) -> None:
    """Atomic snapshot write + sidecar sha256 of the main file.

    Uses the shared v4 ``de4sdv.semantic.corpus_cache`` format for real
    deployment runtimes (matching deploy-seeded snapshots and MCP caches) and
    keeps the legacy v3 writer for minimal unit-test stubs.
    """
    if _supports_v4_corpus_cache(service):
        from de4sdv.semantic.corpus_cache import write_corpus_snapshot

        write_corpus_snapshot(service, elements, directory=_snapshot_dir())
        return
    path = _snapshot_path(service)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    payload = {
        **_snapshot_identity(service),
        "element_count": len(elements),
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "elements": elements,
    }
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
    path.with_suffix(".json.sha256").write_text(digest, encoding="utf-8")
    os.replace(tmp, path)  # atomic on POSIX


def _snapshot_load(service) -> list[dict] | None:
    """Checksum + identity verified snapshot, or None (any doubt = miss).

    Tries the shared v4 ``de4sdv.semantic.corpus_cache`` format first (strict
    endpoint, binding, semantic-authority, and element-UUID verification,
    including deploy-seeded snapshots), falling back to legacy v3 snapshots on
    miss.
    """
    if _supports_v4_corpus_cache(service):
        from de4sdv.semantic.corpus_cache import load_corpus_snapshot

        loaded = load_corpus_snapshot(service, directory=_snapshot_dir())
        if loaded is not None:
            return loaded
    path = _snapshot_path(service)
    try:
        raw = path.read_bytes()
        expected_digest = path.with_suffix(".json.sha256").read_text().strip()
        if hashlib.sha256(raw).hexdigest() != expected_digest:
            return None
        data = json.loads(raw.decode("utf-8"))
        for key, value in _snapshot_identity(service).items():
            if data.get(key) != value:
                return None
        elements = data.get("elements")
        if not isinstance(elements, list) or not elements:
            return None
        if data.get("element_count") != len(elements):
            return None
        return elements
    except (OSError, ValueError):
        return None


def _load_elements_with_snapshot(service) -> list[dict]:
    """Binding checks FIRST, then snapshot, then network.

    A snapshot is never trusted without the runtime contract passing; a
    corrupted, stale or foreign snapshot (not the validated export the
    binding records) is ignored and the network load overwrites it. The
    network corpus is refused unless it is that export.
    """
    service._require_valid_revision()
    if service._element_cache is not None:
        return service._element_cache
    snap = _snapshot_load(service)
    matches = getattr(service, "corpus_matches", None)
    if snap is not None and (not callable(matches) or matches(snap)):
        service._element_cache = snap
        return snap
    elements = service._elements()  # network cold load (served model enforced)
    try:
        _snapshot_write(service, elements)
    except OSError:
        pass  # snapshot is an optimization, never a correctness gate
    return elements


def start_warmup() -> None:
    """Begin semantic warmup in a background thread (idempotent).

    Sets the status synchronously so callers can label the ask path
    deterministically right after calling this. A failed warmup is NOT
    auto-retried: a retry per ask would hammer the public API with
    concurrent cold loads (each potentially 10-30+ min under
    contention). Recovery from "error" is a process restart; the error
    stays visible via warm_status().
    """
    if not semantic_enabled():
        return
    if _WARM_STATE["status"] in ("warming", "ready", "error"):
        return
    _WARM_STATE.update(status="warming", error=None)

    def _run():
        if not _COLD_LOCK.acquire(blocking=False):
            return  # another warmup owns the cold load
        try:
            service = _runtime()
            _load_elements_with_snapshot(service)
            _WARM_STATE["status"] = "ready"
        except Exception as exc:  # noqa: BLE001 — surfaced via warm_status
            _WARM_STATE.update(status="error", error=str(exc))
        finally:
            _COLD_LOCK.release()

    threading.Thread(target=_run, daemon=True,
                     name="ask-semantic-warmup").start()


def _ref_ids(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        return [str(value.get("@id") or "")]
    if isinstance(value, list):
        return [str(x.get("@id")) for x in value if isinstance(x, dict)]
    return [str(value)]


def api_method_context(service, targets: list[dict],
                       elements: list[dict],
                       *, max_hops: int = 2) -> dict:
    """Derive the ontology-mapped method context for elements.

    Collects every ontology-declared relation family that touches any
    target, then CHAINS: reached elements become pass-2 targets so a
    multi-hop trace (requirement -> evidence contract -> verification
    case) reaches its leaf. Each pass is the same single sweep:

    - requirement_subject_of  (hasSubject: SubjectMembership whose
      memberElement resolves to the element; the owner is the
      requirement declaring the element as subject)
    - verified_by             (verifiedBy, reversed: the element is the
      memberElement of a RequirementVerificationMembership; the owner
      is the verification case — live-proven owner=case,
      member=verified requirement, 50/50 resolvable on the deployed
      API)
    - verifies                (verifiedBy forward: the element IS the
      verification case; each memberElement is a verified requirement)
    - incoming_dependencies   (hasRelevantEvidenceContract as mapped:
      Dependency edges targeting the element; covers evidence-contract
      and derivation dependencies, semantic_strength: relevance)
    - allocated_to            (allocatedTo, the successor of the retired
      realizedBy/deployedTo names: the native allocations from the element,
      read as the method checks and the successor traversal read them
      (``relation_checks``: each end's EndFeatureMembership and authored
      ReferenceSubsetting, a feature-chain end as its last chaining
      feature, counted for the one end pair both ends ground in through
      the validated kernel bindings); the targets are what it is allocated
      to. Derived ``source``/``target`` keys are not read: the export has
      no ``source``. Allocation only, no realization, deployment or
      satisfaction claim. When the allocations cannot be read (an
      unreadable allocation, an end grounding in two layer classes, a
      missing kernel binding), ``allocated_to_unreadable`` says why for the
      element and no target is listed for it)

    Every entry records ``hops`` (1 = direct neighbor of the asked
    element, 2 = reached through one chained element), so a consumer can
    show direct traces only by filtering on hops == 1. Chaining is
    bounded by ``max_hops`` and dedupes by element id, so the sweep is
    finite; entries merge across passes and a family is listed only when
    the model declares it.

    Same-name union applies to every family (subject references inside
    requirements are ReferenceUsage elements while the browsed element
    is typically the PartUsage in its system context; parity-proven
    24/24 for hasSubject against the deployed API). Entries dedupe by
    element id; a family is listed only when the model declares it.
    """
    authority_key = str(getattr(service, "semantic_authority_id", "") or "")
    cache_key = f"{authority_key}|" + ", ".join(sorted(
        str(t.get("@id") or "") for t in targets
    ))
    if cache_key and cache_key in _SEMANTIC_CTX_CACHE:
        return _SEMANTIC_CTX_CACHE[cache_key]

    by_id: dict[str, dict] = {}
    for e in elements:
        eid = e.get("elementId") or e.get("@id")
        if eid:
            by_id[str(eid)] = e

    # allocatedTo is read with the method's reader over the service's own
    # traversal and corpus (one reading per corpus, shared with the method
    # tools and semantic_neighbors). A service without a traversal (a test
    # double) has no allocatedTo family.
    traversal = getattr(service, "traversal", None)
    view = None
    if traversal is not None:
        from de4sdv.semantic.increment_scope import ModelView
        from de4sdv.semantic.relation_checks import check_relation

        view = ModelView(elements, traversal)

    def element_ref(e: dict, role: str) -> dict:
        return {
            role: e.get("declaredName") or e.get("name") or "",
            "sysml_type": str(e.get("@type") or ""),
            "element_id": str(e.get("elementId") or e.get("@id") or ""),
        }

    def collect(target_ids: set[str]) -> tuple[dict, set[str]]:
        """One sweep: families touching target_ids; returns ctx + reached ids."""
        subject_reqs: dict[str, dict] = {}
        verifying_cases: dict[str, dict] = {}
        verified_reqs: dict[str, dict] = {}
        incoming_deps: dict[tuple[str, str], dict] = {}
        allocations: dict[str, dict] = {}
        reached: set[str] = set()
        subject_mapping = service.contract.relationship_mapping("hasSubject")
        subject_types = {
            str(t) for t in subject_mapping.configuration.get(
                "membership_types", ["SubjectMembership"])
        }
        member_prop = str(subject_mapping.configuration.get(
            "member_property", "memberElement"))
        ver_mapping = service.contract.relationship_mapping("verifiedBy")
        rvm_types = {
            str(t) for t in ver_mapping.configuration.get(
                "membership_types", ["RequirementVerificationMembership"])
        }
        dep_mapping = service.contract.relationship_mapping(
            "hasRelevantEvidenceContract")
        dep_types = {
            str(t) for t in dep_mapping.configuration.get(
                "relationship_types", ["Dependency"])
        }
        dep_source_prop = str(dep_mapping.configuration.get(
            "source_property", "source"))
        dep_target_prop = str(dep_mapping.configuration.get(
            "target_property", "target"))
        # O4 Wave C2 (owner decision D4): realizedBy is retired and the
        # contract refuses it (RetiredIdentityError); its successor is
        # allocatedTo, read below with the method's reader.
        service.contract.relationship_mapping("allocatedTo")
        unreadable: dict[str, dict] = {}

        for m in elements:
            mtype = str(m.get("@type") or "")
            if mtype in subject_types:
                if not (target_ids & set(_ref_ids(m.get(member_prop)))):
                    continue
                for oid in _ref_ids(m.get("owningRelatedElement")):
                    owner = by_id.get(oid)
                    if owner is not None:
                        subject_reqs[oid] = element_ref(owner, "requirement")
                        reached.add(oid)
            elif mtype in rvm_types:
                # Deployed payload shape: the member is the verified
                # requirement, the owner is the verification case.
                if target_ids & set(_ref_ids(m.get("memberElement"))):
                    for oid in _ref_ids(m.get("owningRelatedElement")):
                        owner = by_id.get(oid)
                        if owner is not None:
                            verifying_cases[oid] = element_ref(
                                owner, "verification_case")
                            reached.add(oid)
                if target_ids & set(_ref_ids(m.get("owningRelatedElement"))):
                    for mid in _ref_ids(m.get("memberElement")):
                        req = by_id.get(mid)
                        if req is not None:
                            verified_reqs[mid] = element_ref(
                                req, "verified_requirement")
                            reached.add(mid)
            elif mtype in dep_types:
                if target_ids & set(_ref_ids(m.get(dep_target_prop))):
                    for sid in _ref_ids(m.get(dep_source_prop)):
                        src = by_id.get(sid)
                        if src is not None:
                            incoming_deps[
                                (sid, str(m.get("@id") or ""))
                            ] = {
                                **element_ref(src, "source_element"),
                                "dependency": (
                                    m.get("declaredName") or m.get("name") or ""
                                ),
                            }
                            reached.add(sid)
        if view is not None:
            for subject in sorted(target_ids & set(by_id)):
                result = check_relation(view, "allocatedTo", subject)
                if result.problem:
                    unreadable[subject] = {"reason": result.detail,
                                           "element_id": subject}
                    continue
                for tid, _allocation in result.hops:
                    tgt = by_id.get(tid)
                    if tgt is not None:
                        allocations[tid] = element_ref(
                            tgt, "allocation_target")
                        reached.add(tid)
        families: dict[str, list] = {}
        if subject_reqs:
            families["requirement_subject_of"] = sorted(
                subject_reqs.values(),
                key=lambda r: (r["requirement"], r["element_id"]))
        if verifying_cases:
            families["verified_by"] = sorted(
                verifying_cases.values(),
                key=lambda r: (r["verification_case"], r["element_id"]))
        if verified_reqs:
            families["verifies"] = sorted(
                verified_reqs.values(),
                key=lambda r: (r["verified_requirement"], r["element_id"]))
        if incoming_deps:
            families["incoming_dependencies"] = sorted(
                incoming_deps.values(),
                key=lambda r: (r["source_element"], r["element_id"]))
        if allocations:
            families["allocated_to"] = sorted(
                allocations.values(),
                key=lambda r: (r["allocation_target"], r["element_id"]))
        if unreadable:
            families["allocated_to_unreadable"] = sorted(
                unreadable.values(), key=lambda r: r["element_id"])
        return families, reached

    merged: dict[str, dict[str, dict]] = {}
    target_ids = {str(t.get("@id") or "") for t in targets}
    target_ids.discard("")
    frontier: set[str] = set(target_ids)
    seen_ids: set[str] = set(target_ids)
    for hop in range(1, max(1, max_hops) + 1):
        if not frontier:
            break
        families, reached = collect(frontier)
        for family, entries in families.items():
            bucket = merged.setdefault(family, {})
            for entry in entries:
                key = entry.get("element_id") or ""
                if not key:
                    continue
                existing = bucket.get(key)
                if existing is None:
                    entry["hops"] = hop
                    bucket[key] = entry
        frontier = {
            rid for rid in reached
            if rid not in seen_ids
        }
        seen_ids |= frontier

    ctx: dict = {}
    for family, bucket in merged.items():
        ctx[family] = sorted(
            bucket.values(),
            key=lambda r: (
                next(iter(v for k, v in r.items()
                          if k not in ("sysml_type", "element_id", "hops")),
                     ""),
                r["element_id"],
            ))
    if ctx:
        ctx["derivation"] = (
            "API-derived: ontology-declared predicates over the deployed "
            "SysML v2 revision (hasSubject, verifiedBy both directions, "
            "hasRelevantEvidenceContract incoming, allocatedTo outgoing), "
            "chained to "
            f"{max(1, max_hops)} hop(s) so multi-hop traces reach their "
            "leaf; entries carry hops (1 = direct neighbor of the asked "
            "element), same-name elements united"
        )
    if cache_key:
        _SEMANTIC_CTX_CACHE[cache_key] = ctx
    return ctx


def build_method_context_api(
    ref, files, *, expected_viewer_git_revision: str | None = None,
) -> tuple[dict, str]:
    """Method context for an element with an explicit derivation label.

    Returns (context, path). API failures fall back to regex and the
    returned path marker says exactly what served the evidence. The ask
    path NEVER blocks on the cold load: while the corpus is loading the
    regex result is served with the "regex:warming" label. When the viewer
    supplies its immutable revision, the actual runtime binding must match
    before corpus access, cache reuse, or API method context. Unbound/mismatched
    revisions keep explicitly labeled source-only context.
    """
    if semantic_enabled():
        if _WARM_STATE["status"] == "error":
            return (
                _regex_fallback(ref, files),
                "regex:warmup-failed",
            )
        try:
            service = _runtime()
        except Exception as exc:  # noqa: BLE001 — degrade explicitly
            return (
                _regex_fallback(ref, files),
                f"regex:fallback:{type(exc).__name__}",
            )
        if expected_viewer_git_revision is not None:
            api_revision = getattr(getattr(service, "binding", None), "git_commit", None)
            if not isinstance(api_revision, str) or not re.fullmatch(
                r"[0-9a-f]{40}", api_revision,
            ):
                return _regex_fallback(ref, files), "regex:api-revision-unbound"
            if api_revision != expected_viewer_git_revision:
                return _regex_fallback(ref, files), "regex:revision-mismatch"
        if getattr(service, "_element_cache", None) is None:
            # cold process: warm up in the background, answer now
            start_warmup()
            status = _WARM_STATE["status"]
            label = ("regex:warming" if status == "warming"
                     else "regex:warmup-failed")
            return _regex_fallback(ref, files), label
        elements = service._element_cache or []
        matches = [
            e for e in elements
            if (e.get("declaredName") or e.get("name")) == ref.name
        ]
        if not matches:
            return {}, "api:no-match"
        ctx = api_method_context(service, matches, elements)
        if ctx:
            return ctx, "api"
        return {}, "api:empty"
    return _regex_fallback(ref, files), "regex"


def _regex_fallback(ref, files):
    from tools.sysml_html_viewer.ask_model import build_method_context
    return build_method_context(ref, files)

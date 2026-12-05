"""Tests for the API-derived method context (ask-model increment B).

The deployed API is never called in tests: the semantic runtime is
monkeypatched. Fixtures are synthetic (no model mirrors). The ladder
under test: semantic off -> "regex"; on + runtime works -> "api";
on + runtime fails -> explicit "regex:fallback:<Error>".
"""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools.sysml_html_viewer import ask_model_semantic as ams  # noqa: E402
from tools.sysml_html_viewer.model_parse import (  # noqa: E402
    build_member_index,
    load_model,
)


FIXTURE = """\
package SemanticFixture {
  part def ProductLineMemberProduct;
  part systemCtx {
    part memberProduct : ProductLineMemberProduct;
  }
  requirement needBounded : Need {
    doc /* N-SEM-001 draft bounded need. */
    subject memberProduct : ProductLineMemberProduct;
  }
}
"""


@pytest.fixture()
def fixture_repo(tmp_path):
    base = tmp_path / "repo"
    (base / "textual-notation-of-model" / "packages" / "fix").mkdir(
        parents=True
    )
    (base / "textual-notation-of-model" / "packages" / "fix"
     / "m.sysml").write_text(FIXTURE, encoding="utf-8")
    return base


def _resolve(fixture_repo):
    files = load_model(fixture_repo, ["textual-notation-of-model"])
    index = build_member_index(files)
    ref, _ = ams._regex_fallback.__globals__["resolve_element"](
        index, "memberProduct"
    ) if False else (None, None)
    # resolve directly (same helper ask_model uses)
    from tools.sysml_html_viewer.ask_model import resolve_element
    ref, cands = resolve_element(index, "memberProduct")
    return ref, files


def test_semantic_disabled_returns_regex(fixture_repo, monkeypatch):
    monkeypatch.delenv("NOUS_ASK_SEMANTIC", raising=False)
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "regex"
    # the fixture declares the subject relation; regex finds it
    subs = ctx.get("requirement_subject_of", [])
    assert any(s.get("id") == "N-SEM-001" for s in subs)


@pytest.mark.parametrize("api_revision", ["b" * 40, None])
def test_viewer_revision_guard_checks_actual_runtime_binding(
    fixture_repo, monkeypatch, api_revision,
):
    from types import SimpleNamespace

    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_WARM_STATE", {"status": "ready", "error": None})
    service = SimpleNamespace(
        binding=SimpleNamespace(git_commit=api_revision), _element_cache=[],
    )
    monkeypatch.setattr(ams, "_runtime", lambda: service)
    monkeypatch.setattr(
        ams, "start_warmup",
        lambda: pytest.fail("mismatched viewer must not warm/query an API corpus"),
    )
    ref, files = _resolve(fixture_repo)
    context, source = ams.build_method_context_api(
        ref, files, expected_viewer_git_revision="a" * 40,
    )
    assert source == (
        "regex:revision-mismatch" if api_revision else
        "regex:api-revision-unbound"
    )
    assert context.get("requirement_subject_of"), "source-only context is retained"


def test_matching_viewer_revision_can_reach_api_context(fixture_repo, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_WARM_STATE", {"status": "ready", "error": None})
    monkeypatch.setattr(
        ams, "_runtime", lambda: SimpleNamespace(
            binding=SimpleNamespace(git_commit="a" * 40), _element_cache=[],
        ),
    )
    ref, files = _resolve(fixture_repo)
    context, source = ams.build_method_context_api(
        ref, files, expected_viewer_git_revision="a" * 40,
    )
    assert context == {}
    assert source == "api:no-match", "matching binding retains API empty-result semantics"


def test_semantic_off_explicit_zero_gives_regex(fixture_repo, monkeypatch):
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "0")
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "regex"


_MAPPINGS = {
    "hasSubject": {
        "membership_types": ["SubjectMembership"],
        "member_property": "memberElement",
        "owner_types": ["RequirementUsage"],
    },
    "verifiedBy": {
        "membership_types": ["RequirementVerificationMembership"],
    },
    "hasRelevantEvidenceContract": {
        "relationship_types": ["Dependency"],
        "source_property": "source",
        "target_property": "target",
    },
    "allocatedTo": {
        "relationship_types": ["AllocationUsage"],
    },
}


class _FakeContract:
    def relationship_mapping(self, predicate):
        # The real model contract decides name validity: a retired or
        # refused name raises RetiredIdentityError here exactly as in
        # production, so a fake can never hide a retired-name call (R2).
        from model_contract_fixtures import model_contract

        model_contract().relationship_mapping(predicate)
        return type("M", (), {"configuration": _MAPPINGS[predicate]})()


class _FakeService:
    contract = _FakeContract()

    def __init__(self):
        # a warm runtime: the element corpus is already loaded
        self._element_cache = self._build_elements()

    @staticmethod
    def _build_elements():
        # API payload shapes: SubjectMembership referencing its subject
        # through memberElement and its owner through owningRelatedElement
        return [
            {
                "@type": "RequirementUsage",
                "@id": "req-1",
                "declaredName": "needBoundedApi",
            },
            {
                "@type": "SubjectMembership",
                "@id": "sm-1",
                "memberElement": {"@id": "subj-1"},
                "owningRelatedElement": {"@id": "req-1"},
            },
            {
                "@type": "PartUsage",
                "@id": "subj-1",
                "declaredName": "memberProduct",
                "owningRelatedElement": {"@id": "ctx-1"},
            },
            {
                "@type": "PartUsage",
                "@id": "ctx-1",
                "declaredName": "systemCtx",
            },
        ]


def test_api_path_returns_derived_subjects(fixture_repo, monkeypatch):
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_runtime", lambda: _FakeService())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    subs = ctx.get("requirement_subject_of", [])
    assert len(subs) == 1
    assert subs[0]["requirement"] == "needBoundedApi"
    assert subs[0]["sysml_type"] == "RequirementUsage"
    assert "element_id" in subs[0]
    assert "API-derived" in ctx["derivation"]
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_same_name_union_across_reference_usages(fixture_repo,
                                                     monkeypatch):
    """Subject refs inside requirements are ReferenceUsage elements while
    the browsed element is the PartUsage: union-by-name must collect all
    requirements (the live-verified memberProduct shape)."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _UnionService(_FakeService):
        @staticmethod
        def _build_elements():
            return [
                # the browsed PartUsage: no membership points at it
                {"@type": "PartUsage", "@id": "part-1",
                 "declaredName": "memberProduct",
                 "owningRelatedElement": {"@id": "ctx-1"}},
                {"@type": "PartUsage", "@id": "ctx-1",
                 "declaredName": "systemCtx"},
                # subject reference usages inside requirements
                {"@type": "ReferenceUsage", "@id": "subj-a",
                 "declaredName": "memberProduct"},
                {"@type": "ReferenceUsage", "@id": "subj-b",
                 "declaredName": "memberProduct"},
                # two requirements, each owning one membership
                {"@type": "RequirementUsage", "@id": "req-1",
                 "declaredName": "needBoundedApi"},
                {"@type": "RequirementUsage", "@id": "req-2",
                 "declaredName": "reqOtherApi"},
                {"@type": "SubjectMembership", "@id": "sm-1",
                 "memberElement": {"@id": "subj-a"},
                 "owningRelatedElement": {"@id": "req-1"}},
                {"@type": "SubjectMembership", "@id": "sm-2",
                 "memberElement": {"@id": "subj-b"},
                 "owningRelatedElement": {"@id": "req-2"}},
            ]

    monkeypatch.setattr(ams, "_runtime", lambda: _UnionService())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    subs = ctx.get("requirement_subject_of", [])
    assert {s["requirement"] for s in subs} == {
        "needBoundedApi", "reqOtherApi"
    }
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_dedupes_shared_subject_across_requirements(fixture_repo,
                                                        monkeypatch):
    """One ReferenceUsage referenced by two memberships: dedupe by owner."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _SharedService(_FakeService):
        @staticmethod
        def _build_elements():
            return [
                {"@type": "ReferenceUsage", "@id": "subj-1",
                 "declaredName": "memberProduct"},
                {"@type": "RequirementUsage", "@id": "req-1",
                 "declaredName": "needA"},
                {"@type": "RequirementUsage", "@id": "req-2",
                 "declaredName": "needB"},
                {"@type": "SubjectMembership", "@id": "sm-1",
                 "memberElement": {"@id": "subj-1"},
                 "owningRelatedElement": {"@id": "req-1"}},
                {"@type": "SubjectMembership", "@id": "sm-2",
                 "memberElement": {"@id": "subj-1"},
                 "owningRelatedElement": {"@id": "req-2"}},
            ]

    monkeypatch.setattr(ams, "_runtime", lambda: _SharedService())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    subs = ctx.get("requirement_subject_of", [])
    assert {s["requirement"] for s in subs} == {"needA", "needB"}
    ams._SEMANTIC_CTX_CACHE.clear()


# ---- coverage upgrade: every ontology-mapped relation family --------------


def _browsed_requirement_corpus():
    """Corpus for the verified_by direction (live-proven payload shape:
    RVM memberElement = verified requirement, owner = verification case).
    The browsed element is named memberProduct (the fixture resolves it)."""
    return [
        {"@type": "RequirementUsage", "@id": "req-v",
         "declaredName": "memberProduct"},
        {"@type": "RequirementUsage", "@id": "case-1",
         "declaredName": "evidenceObjective"},
        {"@type": "RequirementVerificationMembership", "@id": "rvm-1",
         "memberElement": {"@id": "req-v"},
         "owningRelatedElement": {"@id": "case-1"}},
    ]


def test_api_verified_by_reversed_direction(fixture_repo, monkeypatch):
    """A verified requirement lists its verification cases (owner=case)."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _Service(_FakeService):
        _build_elements = staticmethod(_browsed_requirement_corpus)

    monkeypatch.setattr(ams, "_runtime", lambda: _Service())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    assert ctx["verified_by"] == [{
        "verification_case": "evidenceObjective",
        "sysml_type": "RequirementUsage",
        "element_id": "case-1",
        "hops": 1,
    }]
    # Chained pass 2: from the reached verification case, the forward
    # direction (verifies) lists the requirements it verifies at hops=2.
    assert ctx["verifies"] == [{
        "verified_requirement": "memberProduct",
        "sysml_type": "RequirementUsage",
        "element_id": "req-v",
        "hops": 2,
    }]
    assert "incoming_dependencies" not in ctx
    assert "allocated_to" not in ctx
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_verifies_forward_direction(fixture_repo, monkeypatch):
    """A verification case lists the requirements its RVMs verify."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _Service(_FakeService):
        @staticmethod
        def _build_elements():
            return [
                {"@type": "RequirementUsage", "@id": "case-1",
                 "declaredName": "memberProduct"},
                {"@type": "RequirementUsage", "@id": "req-1",
                 "declaredName": "evidenceContractStateOwnership"},
                {"@type": "RequirementVerificationMembership",
                 "@id": "rvm-1",
                 "memberElement": {"@id": "req-1"},
                 "owningRelatedElement": {"@id": "case-1"}},
            ]

    monkeypatch.setattr(ams, "_runtime", lambda: _Service())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    assert ctx["verifies"] == [{
        "verified_requirement": "evidenceContractStateOwnership",
        "sysml_type": "RequirementUsage",
        "element_id": "req-1",
        "hops": 1,
    }]
    # Chained pass 2: the reverse direction (verified_by) lists the same
    # verification case at hops=2 — multi-hop now reaches both endpoints.
    assert ctx["verified_by"] == [{
        "verification_case": "memberProduct",
        "sysml_type": "RequirementUsage",
        "element_id": "case-1",
        "hops": 2,
    }]
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_incoming_dependencies_with_dependency_name(
        fixture_repo, monkeypatch):
    """Dependency edges targeting the element list their source element
    and the dependency's own name (evidence-contract / derivation)."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _Service(_FakeService):
        @staticmethod
        def _build_elements():
            return [
                {"@type": "RequirementUsage", "@id": "req-t",
                 "declaredName": "memberProduct"},
                {"@type": "RequirementUsage", "@id": "req-s",
                 "declaredName": "reqRealAAOSRendering"},
                {"@type": "Dependency", "@id": "dep-1",
                 "declaredName": "reqRealAAOSRenderingDerivedFromCorrelatableEvidence",
                 "source": [{"@id": "req-s"}],
                 "target": [{"@id": "req-t"}]},
            ]

    monkeypatch.setattr(ams, "_runtime", lambda: _Service())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    assert ctx["incoming_dependencies"] == [{
        "source_element": "reqRealAAOSRendering",
        "sysml_type": "RequirementUsage",
        "element_id": "req-s",
        "dependency": "reqRealAAOSRenderingDerivedFromCorrelatableEvidence",
        "hops": 1,
    }]
    ams._SEMANTIC_CTX_CACHE.clear()


def _native_service(*, names=None, extra=()):
    """The production service assembly over export-shaped synthetic connectors (``edge`` and
    ``fixture_service`` in test_trace_vocabulary_traversal): its traversal reads allocations with the
    method's reader. ``names`` gives usages a declared name; ``extra`` adds elements. Warm: the corpus
    is loaded, and nothing has been read from it yet."""
    from test_trace_vocabulary_traversal import fixture_service

    service, elements, _binding, _contract = fixture_service()
    for identifier, name in (names or {}).items():
        next(e for e in elements if e["@id"] == identifier)["declaredName"] = name
    elements.extend(extra)
    service._elements()
    return service, elements


def test_api_allocated_to_reads_native_allocations_as_the_method_does(fixture_repo, monkeypatch):
    """The allocated_to family lists the native allocations from the element, read with the
    method's reader from the export's end shape, and the second hop follows the next layer's
    allocation. A connector with derived source/target keys and no ends is no fact."""
    from test_trace_vocabulary_traversal import edge

    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    service, _elements = _native_service(
        names={"use-Requirement": "memberProduct", "use-Function": "signalTranslator",
               "use-LogicalElement": "signalRelay"},
        extra=[*edge("AllocationUsage", "use-Function", "use-LogicalElement", name="logical"),
               {"@id": "derived-only", "@type": "AllocationUsage", "owningNamespace": {"@id": "context"},
                "source": [{"@id": "use-Requirement"}], "target": [{"@id": "use-PhysicalElement"}]}])
    monkeypatch.setattr(ams, "_runtime", lambda: service)
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    assert ctx["allocated_to"] == [
        {"allocation_target": "signalRelay", "sysml_type": "PartUsage",
         "element_id": "use-LogicalElement", "hops": 2},
        {"allocation_target": "signalTranslator", "sysml_type": "ActionUsage",
         "element_id": "use-Function", "hops": 1},
    ]
    assert "allocated_to_unreadable" not in ctx
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_allocated_to_matches_the_method_and_the_traversal_on_native_shapes():
    """For every source of the three layers, the Ask's direct allocated_to targets are the method
    check's targets and the semantic service's allocatedTo neighbors."""
    from de4sdv.semantic.increment_scope import ModelView
    from de4sdv.semantic.relation_checks import check_relation
    from test_trace_vocabulary_traversal import edge

    service, elements = _native_service(extra=[
        *edge("AllocationUsage", "use-Function", "use-LogicalElement", name="logical"),
        *edge("AllocationUsage", "use-LogicalElement", "use-PhysicalElement", name="physical"),
        *edge("AllocationUsage", "use-Need", "use-Function", name="no-end-pair")])
    view = ModelView(elements, service.traversal)
    by_id = {e["@id"]: e for e in elements}
    ams._SEMANTIC_CTX_CACHE.clear()
    try:
        for subject in ("use-Requirement", "use-Function", "use-LogicalElement", "use-Need"):
            context = ams.api_method_context(service, [by_id[subject]], elements, max_hops=1)
            asked = {entry["element_id"] for entry in context.get("allocated_to", ())}
            method = set(check_relation(view, "allocatedTo", subject).targets)
            served = {e["target"] for e in service.semantic_neighbors(subject, predicates=["allocatedTo"])["edges"]}
            assert asked == method == served, subject
    finally:
        ams._SEMANTIC_CTX_CACHE.clear()
    assert method == set()  # use-Need grounds in no end pair


def test_api_allocated_to_says_why_when_the_allocations_cannot_be_read():
    """An allocation the reader refuses (its end names a feature not in the revision) leaves the
    element without targets and with the method's reason, never with an empty list."""
    from de4sdv.semantic.increment_scope import ModelView
    from de4sdv.semantic.relation_checks import check_relation

    service, elements = _native_service()
    next(e for e in elements if e["@id"] == "allocation-target-reference").update(
        general={"@id": "missing"}, subsettedFeature={"@id": "missing"}, referencedFeature={"@id": "missing"})
    by_id = {e["@id"]: e for e in elements}
    ams._SEMANTIC_CTX_CACHE.clear()
    try:
        context = ams.api_method_context(service, [by_id["use-Requirement"]], elements, max_hops=1)
    finally:
        ams._SEMANTIC_CTX_CACHE.clear()
    method = check_relation(ModelView(elements, service.traversal), "allocatedTo", "use-Requirement")
    assert "allocated_to" not in context
    assert context["allocated_to_unreadable"] == [
        {"reason": method.detail, "element_id": "use-Requirement", "hops": 1}]
    assert method.detail.startswith("1 allocation cannot be read, so absence cannot be established")


def test_api_derivation_names_all_predicates(fixture_repo, monkeypatch):
    """The derivation label names every ontology predicate consulted."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _Service(_FakeService):
        _build_elements = staticmethod(_browsed_requirement_corpus)

    monkeypatch.setattr(ams, "_runtime", lambda: _Service())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    for predicate in ("hasSubject", "verifiedBy",
                      "hasRelevantEvidenceContract", "allocatedTo"):
        assert predicate in ctx["derivation"]
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_failure_degrades_to_labeled_regex(fixture_repo, monkeypatch):
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    def boom():
        raise RuntimeError("binding mismatch")

    monkeypatch.setattr(ams, "_runtime", boom)
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path.startswith("regex:fallback:")
    assert "binding mismatch" in path or "RuntimeError" in path
    # evidence still complete: regex found the fixture's subject relation
    subs = ctx.get("requirement_subject_of", [])
    assert any(s.get("id") == "N-SEM-001" for s in subs)


def test_api_empty_context_reports_api_empty(fixture_repo, monkeypatch):
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    class _NoMatch(_FakeService):
        def __init__(self):
            self._element_cache = []

    monkeypatch.setattr(ams, "_runtime", lambda: _NoMatch())
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api:no-match"
    assert ctx == {}


def test_runtime_contract_missing_sha_fails_closed(fixture_repo, monkeypatch):
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.delenv("DE4SDV_EXPECTED_GIT_SHA", raising=False)
    monkeypatch.delenv("DE4SDV_REVISION_BINDING", raising=False)
    with pytest.raises(RuntimeError, match="missing DE4SDV_EXPECTED_GIT_SHA"):
        ams._runtime()


# ---- cold-load policy: snapshot + warmup, visitors never wait ------------

class _Binding:
    git_commit = "sha-test"
    sysml_project_id = "proj-1"
    sysml_commit_id = "commit-1"


class _SnapshotService:
    """Minimal surface for the snapshot functions (no network)."""
    binding = _Binding()
    _element_cache = None
    semantic_authority_id = "de4sdv.o0-o1-authored-v1"


@pytest.fixture()
def snapshot_env(tmp_path, monkeypatch):
    monkeypatch.setattr(ams, "_snapshot_dir", lambda: tmp_path / "snaps")
    return tmp_path / "snaps"


def _fake_elements():
    return [{"@type": "PartUsage", "@id": "e-1", "declaredName": "x"}]


def test_snapshot_roundtrip(snapshot_env):
    """Save then load returns the same elements; tamper and stale
    identity are rejected (authority-aware v2 snapshot identity)."""
    service = _SnapshotService()
    d = snapshot_env
    ams._snapshot_write(service, _fake_elements())
    loaded = ams._snapshot_load(service)
    assert loaded == _fake_elements()

    # tampered content -> checksum mismatch -> miss
    path = ams._snapshot_path(service)
    path.write_text(path.read_text().replace("PartUsage", "PartUsagX"),
                    encoding="utf-8")
    assert ams._snapshot_load(service) is None

    # stale identity -> miss
    ams._snapshot_write(service, _fake_elements())
    data = json.loads(path.read_text())
    data["sysml_commit_id"] = "other-commit"
    path.write_text(json.dumps(data))
    assert ams._snapshot_load(service) is None

    # different semantic authority -> miss (never reinterpretation)
    class _OtherAuthority(_SnapshotService):
        semantic_authority_id = "o3-candidate:o3b-deadbeef"

    ams._snapshot_write(service, _fake_elements())
    assert ams._snapshot_load(_OtherAuthority()) is None


def test_warming_ask_never_blocks_and_labels(snapshot_env, fixture_repo,
                                             monkeypatch):
    """Cold process: /ask serves regex immediately with the warming label
    while the background warmup runs; a warm runtime answers 'api'."""
    import threading
    import time as _time

    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_snapshot_dir",
                        lambda: snapshot_env)
    ams._SEMANTIC_CTX_CACHE.clear()
    ams._WARM_STATE.update(status="idle", error=None)

    release = threading.Event()

    class _ColdSlowService:
        """Production shape: fast runtime build; the network element load
        is the slow part and runs in the warmup thread."""
        contract = _FakeContract()
        binding = _Binding()
        _element_cache = None

        def _require_valid_revision(self):
            pass

        def _elements(self):
            release.wait(timeout=15)  # simulates the paginated network load
            return _fake_elements()

    def slow_runtime():
        return _ColdSlowService()

    monkeypatch.setattr(ams, "_runtime", slow_runtime)

    ref, files = _resolve(fixture_repo)

    # 1. ask while cold -> immediate regex:warming, no blocking
    t0 = _time.time()
    ctx, path = ams.build_method_context_api(ref, files)
    elapsed = _time.time() - t0
    assert path == "regex:warming"
    assert elapsed < 2.0  # did NOT wait for the cold load
    subs = ctx.get("requirement_subject_of", [])
    assert any(s.get("id") == "N-SEM-001" for s in subs)
    assert ams.warm_status()["status"] == "warming"

    # 2. warmup completes -> status ready; next ask takes the api path
    release.set()
    for _ in range(100):
        if ams.warm_status()["status"] == "ready":
            break
        _time.sleep(0.05)
    assert ams.warm_status()["status"] == "ready"

    # warm the real runtime into the module state and re-ask
    warm = _FakeService()
    monkeypatch.setattr(ams, "_runtime", lambda: warm)
    warm._element_cache = warm._build_elements()
    ams._WARM_STATE["status"] = "ready"
    ctx2, path2 = ams.build_method_context_api(ref, files)
    assert path2 == "api"
    ams._SEMANTIC_CTX_CACHE.clear()
    ams._WARM_STATE["status"] = "idle"


def test_warmup_failure_labels_ask_path(fixture_repo, monkeypatch):
    """A failed warmup is visible in the label, not silent."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")

    def boom():
        raise RuntimeError("snapshot unusable and network down")

    monkeypatch.setattr(ams, "_runtime", boom)
    ams._SEMANTIC_CTX_CACHE.clear()
    ams._WARM_STATE.update(status="idle", error=None)
    ref, files = _resolve(fixture_repo)

    # simulate the state after a failed background warmup
    ams._WARM_STATE["status"] = "error"
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "regex:warmup-failed"
    subs = ctx.get("requirement_subject_of", [])
    assert any(s.get("id") == "N-SEM-001" for s in subs)
    ams._WARM_STATE.update(status="idle", error=None)


def _join_warmup_threads() -> None:
    for thread in threading.enumerate():
        if thread.name == "ask-semantic-warmup":
            thread.join(timeout=10)
            assert not thread.is_alive(), "the warm-up thread did not finish"


def test_start_warmup_reports_error_with_the_reason_when_the_runtime_refuses(monkeypatch):
    """The state the deploy workflow's warm-up wait stops at, written by the
    warm-up thread itself: ``error`` with the runtime's reason."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_WARM_STATE", {"status": "idle", "error": None})

    def refused_runtime():
        raise RuntimeError("served-model check failed: drift")

    monkeypatch.setattr(ams, "_runtime", refused_runtime)
    ams.start_warmup()
    _join_warmup_threads()
    status = ams.warm_status()
    assert status["status"] == "error"
    assert status["error"] == "served-model check failed: drift"


def test_start_warmup_does_not_retry_after_an_error(monkeypatch):
    """Recovery from ``error`` is a process restart: a second call neither
    rebuilds the runtime nor leaves the error state, which is why the deploy
    workflow stops waiting at once."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_WARM_STATE", {"status": "idle", "error": None})
    attempts: list[int] = []

    def refused_runtime():
        attempts.append(1)
        raise RuntimeError("binding records another served model")

    monkeypatch.setattr(ams, "_runtime", refused_runtime)
    ams.start_warmup()
    _join_warmup_threads()
    ams.start_warmup()
    _join_warmup_threads()
    assert attempts == [1]
    status = ams.warm_status()
    assert status["status"] == "error"
    assert status["error"] == "binding records another served model"


class _ChainService(_FakeService):
    """Requirement -> evidence contract (Dependency) -> verification case
    (RequirementVerificationMembership): the verification leaf is only
    reachable at hop 2."""

    @staticmethod
    def _build_elements():
        return [
            {"@type": "RequirementUsage", "@id": "req-1",
             "declaredName": "reqExample"},
            {"@type": "Dependency", "@id": "dep-1",
             "source": [{"@id": "ev-1"}],
             "target": [{"@id": "req-1"}]},
            {"@type": "RequirementUsage", "@id": "ev-1",
             "declaredName": "evidenceContractNominalPath"},
            {"@type": "RequirementVerificationMembership", "@id": "rvm-1",
             "memberElement": [{"@id": "ev-1"}],
             "owningRelatedElement": {"@id": "vc-1"}},
            {"@type": "VerificationCaseUsage", "@id": "vc-1",
             "declaredName": "nominalPathVerification"},
        ]


def test_api_context_chains_to_verification_leaf_at_hop_2(fixture_repo, monkeypatch):
    """A requirement's verification cases attach to its evidence contracts,
    one hop away: the chained context must reach the verification-case leaf
    and label it hops=2, while the direct dependency stays hops=1."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    monkeypatch.setattr(ams, "_runtime", lambda: _ChainService())
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    service = _ChainService()
    elements = service._element_cache
    target = next(e for e in elements if e["@id"] == "req-1")
    ctx = ams.api_method_context(service, [target], elements, max_hops=2)
    deps = ctx.get("incoming_dependencies", [])
    assert [d["source_element"] for d in deps] == ["evidenceContractNominalPath"]
    assert deps[0]["hops"] == 1
    cases = ctx.get("verified_by", [])
    assert [c["verification_case"] for c in cases] == ["nominalPathVerification"]
    assert cases[0]["hops"] == 2
    ams._SEMANTIC_CTX_CACHE.clear()


def test_api_context_max_hops_1_keeps_direct_only(monkeypatch):
    """max_hops=1 preserves the old one-hop contract: no verification-case
    leaf when it attaches to a chained element."""
    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    service = _ChainService()
    elements = service._element_cache
    target = next(e for e in elements if e["@id"] == "req-1")
    ctx = ams.api_method_context(service, [target], elements, max_hops=1)
    assert [d["source_element"] for d in ctx.get("incoming_dependencies", [])] \
        == ["evidenceContractNominalPath"]
    assert ctx.get("verified_by") is None


def test_real_model_contract_serves_api_method_context(fixture_repo, monkeypatch):
    """R2 (O4 Wave C2 review): against the REAL model-built kernel contract
    (no fake), an element with traces is answered from the API
    (``method_context_source == "api"``), never a regex fallback. A sweep
    that asks the contract for a retired name (``realizedBy``) raises
    ``RetiredIdentityError`` here and fails this test."""
    from model_contract_fixtures import model_contract
    from test_trace_vocabulary_traversal import _owned_member, edge

    monkeypatch.setenv("NOUS_ASK_SEMANTIC", "1")
    subject_elements = _FakeService._build_elements()
    subj = next(e for e in subject_elements if e["@id"] == "subj-1")
    subj.update(isComposite=True, owningRelationship={"@id": "logical-root-owns-subj-1"})
    service, elements = _native_service(extra=[
        *subject_elements,
        _owned_member("logical-root", "subj-1"),
        _owned_member("physical-root", "fn-1"),
        {"@type": "PartUsage", "@id": "fn-1", "declaredName": "signalTranslator",
         "isComposite": True, "owningRelationship": {"@id": "physical-root-owns-fn-1"}},
        *edge("AllocationUsage", "subj-1", "fn-1", name="alloc-1")])
    next(e for e in elements if e["@id"] == "logical-root")["ownedRelationship"].append(
        {"@id": "logical-root-owns-subj-1"})
    next(e for e in elements if e["@id"] == "physical-root")["ownedRelationship"].append(
        {"@id": "physical-root-owns-fn-1"})
    service._element_cache = None
    service._elements()
    assert service.contract.relationships == model_contract().relationships

    monkeypatch.setattr(ams, "_runtime", lambda: service)
    ams._SEMANTIC_CTX_CACHE.clear()
    ref, files = _resolve(fixture_repo)
    ctx, path = ams.build_method_context_api(ref, files)
    assert path == "api"
    assert ctx["requirement_subject_of"][0]["requirement"] == "needBoundedApi"
    assert ctx["allocated_to"] == [{
        "allocation_target": "signalTranslator",
        "sysml_type": "PartUsage",
        "element_id": "fn-1",
        "hops": 1,
    }]
    assert "allocatedTo outgoing" in ctx["derivation"]
    for retired in ("realizedBy", "deployedTo", "validatedBy",
                    "constrainedBy", "validatesFitnessForUse"):
        assert retired not in ctx["derivation"]
    ams._SEMANTIC_CTX_CACHE.clear()


def test_serve_labels_and_logs_a_retired_identity_failure_distinctly(capsys):
    """R2: the /ask handler's broad except must not hide a retired-identity
    error inside the generic exception label. It gets its own derivation
    label and a distinct stderr line; any other exception names its type."""
    from de4sdv.semantic.kernel_contract import RetiredIdentityError
    from tools.sysml_html_viewer import serve

    label = serve._method_context_failure(
        RetiredIdentityError("realizedBy", "retired; use allocatedTo"))
    assert label == "regex:fallback:retired-identity"
    err = capsys.readouterr().err
    assert "RETIRED IDENTITY" in err
    assert "realizedBy: retired; use allocatedTo" in err

    label = serve._method_context_failure(ValueError("boom"))
    assert label == "regex:fallback:exception:ValueError"
    assert "ValueError: boom" in capsys.readouterr().err

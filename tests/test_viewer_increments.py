"""Tests for the Increments viewer page, its API projection, and verifiers.

The page carries no model copy: increment discovery, per-phase method verdicts,
blocking/advisory method checks, next obligations, model-resident Gap usages,
and IncrementBaselineDecision records arrive from ``/api/increments.json``,
projected from the deployed SysML v2 API corpus by
``tools.sysml_html_viewer.increments_data.build_projection``.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from de4sdv.semantic.increment_discovery import (
    DeclaredIncrement,
    IncrementDiscovery,
    UnidentifiedIncrement,
)
from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.export_documents import ExportDocuments
from de4sdv.sysml_api.served_model import ServedModel
from tools.sysml_html_viewer import increments_data as projection

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE = REPO_ROOT / "tools" / "sysml_html_viewer" / "increments.html"
MODEL_FILE = "textual-notation-of-model/packages/features/synth/synth_framing.sysml"
LIB_FILE = ".sysand/lib/synthetic/lib.sysml"


def _membership(owner: str, member: str, identifier: str) -> dict:
    return {
        "@id": identifier,
        "@type": "OwningMembership",
        "memberElement": {"@id": member},
        "ownedRelatedElement": [{"@id": member}],
        "owningRelatedElement": {"@id": owner},
    }


def _elements() -> list[dict]:
    records = [
        {"@id": "pkg-1", "@type": "Package", "declaredName": "SynthFraming"},
        {
            "@id": "inc-1",
            "@type": "PartUsage",
            "declaredName": "synthIncrement",
            "declaredShortName": "INC-SYNTH-001",
            "ownedRelationship": [{"@id": "inc-1-doc-rel"}],
        },
        {"@id": "inc-1-doc", "@type": "Documentation", "body": "Synthetic increment doc."},
        {
            "@id": "charter-1",
            "@type": "PartUsage",
            "declaredName": "synthCharter",
            "ownedRelationship": [{"@id": "charter-1-doc-rel"}],
        },
        {"@id": "charter-1-doc", "@type": "Documentation", "body": "Synthetic charter doc."},
        {
            "@id": "gap-1",
            "@type": "PartUsage",
            "declaredName": "gapSyntheticLimit",
            "declaredShortName": "GAP-SYNTH-001",
            "ownedRelationship": [{"@id": "gap-1-doc-rel"}],
        },
        {"@id": "gap-1-doc", "@type": "Documentation", "body": "Known synthetic gap."},
        {
            "@id": "bl-1",
            "@type": "PartUsage",
            "declaredName": "synthBaselineDecision",
            "ownedRelationship": [{"@id": "bl-1-doc-rel"}],
        },
        {"@id": "bl-1-doc", "@type": "Documentation", "body": "Synthetic baseline accepted."},
        {"@id": "disp-accepted", "@type": "EnumerationUsage", "declaredName": "accepted"},
        {"@id": "unid-1", "@type": "PartUsage", "declaredName": "legacyUsage"},
        {"@id": "lib-el", "@type": "PartDefinition", "declaredName": "LibraryType"},
    ]
    records += [
        _membership("inc-1", "inc-1-doc", "inc-1-doc-rel"),
        _membership("charter-1", "charter-1-doc", "charter-1-doc-rel"),
        _membership("gap-1", "gap-1-doc", "gap-1-doc-rel"),
        _membership("bl-1", "bl-1-doc", "bl-1-doc-rel"),
    ]
    return records


class _FakeView:
    def __init__(self, elements: list[dict], *, missing_classes: set[str] | None = None):
        self._missing = missing_classes or set()
        by_id = {e["@id"]: e for e in elements}

        class _Index:
            def __init__(self):
                self.by_id = by_id

            def qualified_name(self, eid: str) -> str:
                el = by_id.get(eid) or {}
                return f"SynthFraming::{el.get('declaredName') or eid}"

            def feature_values(self, eid: str, name: str):
                if eid == "bl-1" and name == "disposition":
                    return [SimpleNamespace(kind="reference", value="disp-accepted")]
                return []

        self.index = _Index()

    def label(self, eid: str) -> str:
        el = self.index.by_id.get(eid) or {}
        return str(el.get("declaredName") or eid)

    def in_lineage(self, eid: str, cls: str) -> bool:
        if cls in self._missing:
            raise IdentityNotFoundError(f"missing binding for {cls}")
        if cls == "Gap":
            return eid == "gap-1"
        if cls == "IncrementBaselineDecision":
            return eid == "bl-1"
        if cls == "IncrementLifecycleDecision":
            return eid == "bl-1"
        return False


def _fake_evaluation():
    scope = SimpleNamespace(
        scope_packages=("pkg-1",),
        scope_elements=("inc-1", "charter-1", "gap-1", "bl-1", "lib-el"),
    )

    class _Eval:
        evaluation_key = "eval-key-1"

        def __init__(self):
            self.scope = scope

        def status(self):
            return {
                "executable_contract_available": True,
                "assessment_coverage": "ASSESSED",
                "evaluation_state": "COMPLETE",
                "conformance_verdict": "PASS",
                "increment": {
                    "id": "INC-SYNTH-001",
                    "resolution": "resolved",
                    "declared_phases": ["phase0_incrementFraming", "phase11_baseline"],
                    "usage": {
                        "element_id": "inc-1",
                        "name": "synthIncrement",
                        "qualified_name": "SynthFraming::synthIncrement",
                        "short_name": "INC-SYNTH-001",
                    },
                    "charter": {
                        "element_id": "charter-1",
                        "name": "synthCharter",
                        "qualified_name": "SynthFraming::synthCharter",
                    },
                    "package": {
                        "element_id": "pkg-1",
                        "name": "SynthFraming",
                        "qualified_name": "SynthFraming",
                    },
                },
                "coverage": {
                    "phases_with_executable_checks": ["phase0_incrementFraming", "phase11_baseline"],
                    "declared_phases_without_executable_checks": [],
                    "note": "synthetic coverage",
                },
                "phases": [
                    {
                        "phase": "phase0_incrementFraming",
                        "applicability": "unconditional",
                        "coverage": "executable checks at this revision",
                        "executable_checks": 2,
                        "assessment_coverage": "ASSESSED",
                        "evaluation_state": "COMPLETE",
                        "conformance_verdict": "PASS",
                        "phase_exit": "READY",
                        "gates": {"incrementHasIdentifier": "PASS", "incrementHasCharter": "PASS"},
                    },
                    {
                        "phase": "phase11_baseline",
                        "applicability": "declared",
                        "coverage": "executable checks at this revision",
                        "executable_checks": 1,
                        "assessment_coverage": "ASSESSED",
                        "evaluation_state": "COMPLETE",
                        "conformance_verdict": "PASS",
                        "phase_exit": "READY",
                        "gates": {"incrementHasBaselineDecision": "PASS"},
                    },
                ],
            }

        def gaps(self):
            return {
                "blocking": [
                    {
                        "gate": "syntheticBlocking",
                        "phase": "phase5_requirements",
                        "predicate": "requireConstraint",
                        "required": True,
                        "kind": "violation",
                        "conformance_verdict": "FAIL",
                        "evaluation_state": "COMPLETE",
                        "assessment_coverage": "ASSESSED",
                        "reason_codes": ["POPULATION_POLICY_VIOLATION"],
                        "claim_boundary": "Each requirement has a statement.",
                        "what_to_author": "Add at least one RequirementCandidate.",
                        "subjects": [
                            {
                                "element_id": None,
                                "name": "",
                                "diagnostics": ["scope resolved to no subjects"],
                            }
                        ],
                    }
                ],
                "advisory": [
                    {
                        "gate": "advisoryNote",
                        "phase": "phase0_incrementFraming",
                        "predicate": "advisoryPred",
                        "required": False,
                        "kind": "violation",
                        "conformance_verdict": "FAIL",
                        "evaluation_state": "COMPLETE",
                        "assessment_coverage": "ASSESSED",
                        "reason_codes": ["ADVISORY_CHECK"],
                        "claim_boundary": "Advisory note.",
                        "subjects": [{"element_id": "inc-1", "name": "synthIncrement", "short_name": "INC-SYNTH-001"}],
                    }
                ],
            }

        def next_obligation(self):
            return {
                "next": {
                    "stage": "phase5_requirements",
                    "gate": "syntheticBlocking",
                    "predicate": "requireConstraint",
                    "kind": "violation",
                    "what_to_author": "Add at least one RequirementCandidate.",
                },
                "reason": "the first open blocking check in workflow order",
                "vacuous_phases": [],
            }

    return _Eval()


def _service(elements: list[dict]):
    identifiers = [item["@id"] for item in elements]

    class Bundle:
        element_sources = {identifier: MODEL_FILE for identifier in identifiers}
        element_sources["lib-el"] = LIB_FILE
        external_references = ()

    documents = ExportDocuments.from_export(Bundle(), source_export_sha256="a" * 64)
    served = ServedModel.from_elements(elements, source_export_sha256="a" * 64)
    binding = SimpleNamespace(
        git_commit="b" * 40,
        sysml_project_id="project",
        sysml_commit_id="commit",
        scope="full-model",
        semantic_authority=SimpleNamespace(id="sai-synthetic"),
        semantic_validation="passed",
        served_model=served,
        export_documents=documents,
    )
    startup = SimpleNamespace(contract=None, binding_sha256="sha256:" + "c" * 64)
    return SimpleNamespace(binding=binding, startup=startup, traversal=object())


def _discovery():
    return IncrementDiscovery(
        increments=(
            DeclaredIncrement(
                increment_id="INC-SYNTH-001",
                usage={"element_id": "inc-1", "name": "synthIncrement", "short_name": "INC-SYNTH-001"},
                charters=({"element_id": "charter-1", "name": "synthCharter"},),
            ),
        ),
        notes=("synthetic discovery note",),
        not_evaluated=(
            UnidentifiedIncrement(
                usage={"element_id": "unid-1", "name": "legacyUsage"},
                charters=(),
                reason="missing declared short name",
                notes=("synthetic note",),
            ),
        ),
    )


def test_projection_projects_increments_phases_gaps_and_decisions(monkeypatch):
    elements = _elements()
    monkeypatch.setattr(projection, "export_document_inputs", lambda *a, **kw: {})
    monkeypatch.setattr(projection, "ModelView", lambda els, trav, **kw: _FakeView(els))
    monkeypatch.setattr(projection, "declared_increments", lambda view: _discovery())
    monkeypatch.setattr(projection, "evaluate_increment", lambda view, inc_id, *, revision: _fake_evaluation())

    result = projection.build_projection(_service(elements), elements)

    assert result["schema"] == projection.SCHEMA
    assert result["source"]["git_commit"] == "b" * 40
    assert result["source"]["semantic_authority"] == "sai-synthetic"
    assert result["summary"] == {
        "increment_count": 1,
        "pass_count": 1,
        "fail_count": 0,
        "other_count": 0,
        "not_evaluated_count": 1,
        "total_blocking_checks": 1,
        "total_advisory_checks": 1,
        "total_model_gaps": 1,
        "baselined_count": 1,
    }
    assert result["workflow_phases"] == ["phase0_incrementFraming", "phase11_baseline"]
    inc = result["increments"][0]
    assert inc["id"] == "INC-SYNTH-001"
    assert inc["usage"]["doc"] == "Synthetic increment doc."
    assert inc["usage"]["viewer_href"] == f"pages/{MODEL_FILE}.html"
    assert inc["model_gaps"][0]["short_name"] == "GAP-SYNTH-001"
    assert inc["model_gaps"][0]["doc"] == "Known synthetic gap."
    assert inc["baseline_decisions"][0]["disposition"] == "accepted"
    # empty population-violation subjects are filtered out while diagnostics + remedy are preserved
    blocking = inc["method_gaps"]["blocking"][0]
    assert blocking["subjects"] == []
    assert blocking["diagnostics"] == ["scope resolved to no subjects"]
    assert blocking["what_to_author"] == "Add at least one RequirementCandidate."
    assert inc["next_obligation"]["gate"]["phase"] == "phase5_requirements"
    assert inc["next_obligation"]["gate"]["what_to_author"] == "Add at least one RequirementCandidate."
    assert inc["method_gaps"]["advisory"][0]["subjects"][0]["viewer_href"] == f"pages/{MODEL_FILE}.html"
    assert result["not_evaluated"][0]["usage"]["name"] == "legacyUsage"
    # non-viewer roots like .sysand/ never get viewer_href links
    assert projection._viewer_href(LIB_FILE) is None


def test_projection_refuses_missing_export_documents():
    elements = _elements()
    binding = SimpleNamespace(
        git_commit="b" * 40,
        served_model=ServedModel.from_elements(elements, source_export_sha256="a" * 64),
        export_documents=None,
    )
    with pytest.raises(projection.IncrementsProjectionError, match="export documents"):
        projection.build_projection(SimpleNamespace(binding=binding, traversal=object()), elements)


def test_projection_refuses_missing_traversal():
    elements = _elements()
    svc = _service(elements)
    svc.traversal = None
    with pytest.raises(projection.IncrementsProjectionError, match="traversal"):
        projection.build_projection(svc, elements)


def test_projection_refuses_missing_kernel_identity_on_discovery(monkeypatch):
    elements = _elements()
    monkeypatch.setattr(projection, "export_document_inputs", lambda *a, **kw: {})
    monkeypatch.setattr(projection, "ModelView", lambda els, trav, **kw: _FakeView(els))
    monkeypatch.setattr(
        projection,
        "declared_increments",
        lambda view: (_ for _ in ()).throw(IdentityNotFoundError("no EngineeringIncrement binding")),
    )
    with pytest.raises(projection.IncrementsProjectionError, match="cannot discover increments"):
        projection.build_projection(_service(elements), elements)


def test_projection_notes_missing_optional_enrichment_without_name_fallback(monkeypatch):
    elements = _elements()
    monkeypatch.setattr(projection, "export_document_inputs", lambda *a, **kw: {})
    monkeypatch.setattr(
        projection,
        "ModelView",
        lambda els, trav, **kw: _FakeView(els, missing_classes={"Gap", "IncrementBaselineDecision"}),
    )
    monkeypatch.setattr(projection, "declared_increments", lambda view: _discovery())
    monkeypatch.setattr(projection, "evaluate_increment", lambda view, inc_id, *, revision: _fake_evaluation())

    result = projection.build_projection(_service(elements), elements)
    inc = result["increments"][0]
    assert inc["model_gaps"] == []
    assert inc["baseline_decisions"] == []
    assert any("Gap" in note for note in result["notes"])
    assert any("IncrementBaselineDecision" in note for note in result["notes"])


def _page() -> str:
    return PAGE.read_text(encoding="utf-8")


def _js_table(page: str, name: str) -> dict[str, str]:
    match = re.search(r"const %s = \{(.*?)\};" % re.escape(name), page, re.S)
    assert match, f"the page has no {name} table"
    return dict(re.findall(r"'?([\w-]+)'?\s*:\s*'([^']*)'", match.group(1)))


def _help_text(page: str) -> str:
    match = re.search(r'<section id="helpDialog"[^>]*>(.*?)</section>', page, re.S)
    assert match, "the page has no help dialog"
    return re.sub(r"<[^>]+>", " ", match.group(1))


def _js_function(page: str, name: str) -> str:
    match = re.search(r"\b(?:async\s+)?function %s\([^)]*\)\{" % re.escape(name), page)
    assert match, f"the page has no function {name}"
    depth, end = 1, match.end()
    while depth:
        depth += {"{": 1, "}": -1}.get(page[end], 0)
        end += 1
    body = page[match.end():end - 1]
    assert "\nfunction " not in body, f"the body of {name} ran into the next function"
    return body


def test_help_explains_every_verdict_and_exit_tag():
    page = _page()
    text = _help_text(page)
    for label in _js_table(page, "VERDICT_TAGS").values():
        assert label in text, f"the help does not explain the verdict {label}"
    for label in _js_table(page, "EXIT_TAGS").values():
        assert label in text, f"the help does not explain the exit tag {label}"
    for term in ("blocking", "advisory", "Gap", "IncrementBaselineDecision", "not-evaluated", "claim boundary"):
        assert term in text, f"the help does not explain {term}"


def test_page_carries_no_concrete_model_ids():
    # The page must never embed a model copy or specific increment/gap/baseline IDs.
    page = _page()
    assert "api/increments.json" in page
    assert re.search(r"\bINC-[A-Z]", page) is None
    assert re.search(r"\bGAP-[A-Z]", page) is None
    assert re.search(r"\bBL-[A-Z]", page) is None


def test_load_increments_retries_on_warming_and_fails_closed():
    body = _js_function(_page(), "loadIncrements")
    assert "api/increments.json" in body
    assert "res.status === 503" in body
    assert "payload.status === 'warming'" in body
    assert "setTimeout(" in body
    assert "showBanner(" in body


def test_render_matrix_uses_cell_descriptor_and_dynamic_phases():
    body = _js_function(_page(), "renderMatrix")
    assert "state.data.workflow_phases" in body
    assert "cellDescriptor(" in body
    assert "escHtml(" in body
    assert "phase0_incrementFraming" not in body


def test_help_dialog_wires_focus_and_aria_state():
    open_body = _js_function(_page(), "openHelp")
    close_body = _js_function(_page(), "closeHelp")
    assert "aria-expanded', 'true'" in open_body
    assert "dialog.focus()" in open_body
    assert "aria-expanded', 'false'" in close_body
    assert "state.helpOpener.focus()" in close_body


def test_page_and_nav_are_generated_at_the_site_root(tmp_path):
    from tools.sysml_html_viewer.generate import generate

    fixture = REPO_ROOT / "tests" / "fixtures" / "sysml_viewer_model"
    out = tmp_path / "site"
    generate(fixture, out, roots=["textual-notation-of-model/packages"], refs="", public=False)
    page = (out / "increments.html").read_text(encoding="utf-8")
    assert "DE4SDV INCREMENTS" in page
    assert "api/increments.json" in page
    index = (out / "index.html").read_text(encoding="utf-8")
    reqs = (out / "requirements.html").read_text(encoding="utf-8")
    assert 'href="increments.html">Increments</a>' in index
    assert 'href="increments.html">Increments</a>' in reqs


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def _fixture_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    package = repo / "textual-notation-of-model" / "packages" / "fixture"
    package.mkdir(parents=True)
    (package / "fixture.sysml").write_text("package FixturePackage {\n  part def FixturePart;\n}\n", encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    _git(repo, "branch", "-M", "main")
    return repo


def test_page_is_not_emitted_into_a_ref_sub_site(tmp_path):
    from tools.sysml_html_viewer.generate import generate

    repo = _fixture_repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "feature")
    extra = repo / "textual-notation-of-model" / "packages" / "fixture" / "extra.sysml"
    extra.write_text("package Extra {\n  part def Extra;\n}\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "extra")
    _git(repo, "checkout", "-q", "main")

    out = tmp_path / "site"
    assert generate(repo, out, ["textual-notation-of-model/packages"], refs="feature") == 0
    ref_dir = out / "refs" / "feature"
    assert (ref_dir / "index.html").is_file()
    assert not (ref_dir / "increments.html").exists()
    assert "increments.html" not in (ref_dir / "index.html").read_text(encoding="utf-8")
    assert "increments.html" not in (ref_dir / "requirements.html").read_text(encoding="utf-8")


def test_public_api_verifier_reads_increments_projection(monkeypatch):
    from deployment.scripts import verify_public_api as verifier

    model_sha = "b" * 40
    monkeypatch.setattr(verifier, "fetch", lambda url, timeout=60: (200, {}, b"DE4SDV INCREMENTS"))
    monkeypatch.setattr(
        verifier,
        "fetch_json",
        lambda url, timeout=180: {
            "source": {"kind": "sysml-v2-api", "git_commit": model_sha},
            "summary": {"baselined_count": 1},
            "increments": [{"id": "INC-SYNTH-001"}],
        },
    )
    result = verifier.check_increments("https://viewer.example", {"baseline": {"git_commit": model_sha}})
    assert result["increments"] == 1
    assert result["baselined"] == 1

    monkeypatch.setattr(
        verifier,
        "fetch_json",
        lambda url, timeout=180: {
            "source": {"git_commit": "c" * 40},
            "increments": [{"id": "INC-SYNTH-001"}],
        },
    )
    with pytest.raises(verifier.VerificationError, match="deployed model revision"):
        verifier.check_increments("https://viewer.example", {"baseline": {"git_commit": model_sha}})

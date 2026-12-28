from pathlib import Path

import pytest
import yaml

from scripts.generate_view_index import (
    DIAGRAM_PUBLICATION_GAPS,
    artifact_filename,
    collect_views,
    parse_view_spec,
    render_markdown,
    _table_statement_notes,
)
from scripts import check_committed_view_artifacts as committed_view_checker
from scripts.check_committed_view_artifacts import (
    PUBLICATION_ALLOWANCES,
    check_committed_view_artifacts,
)
from scripts.list_view_folders import view_folders


ROOT = Path(__file__).resolve().parents[1]
#: Derived from the model (scripts/list_view_folders.py), never listed by hand.
PUBLISHED_VIEW_FOLDERS = tuple(Path(folder) for folder in view_folders())
WORKFLOW = Path(".github/workflows/privileged-syside-validation.yml")


def test_matrix_view_uses_generated_review_grid_name(tmp_path: Path) -> None:
    folder = tmp_path / "models"
    diagrams = folder / "diagrams"
    diagrams.mkdir(parents=True)
    (folder / "model.sysml").write_text(
        """
        package Example {
          view allocationView : MVD::MatrixView {
            viewpoint selected : SystemFunctionMappingViewpoint {
              frame mappingConcern;
            }
          }
        }
        """,
        encoding="utf-8",
    )
    (diagrams / "diagram-matrix-allocationView.svg").write_text(
        "<svg/>", encoding="utf-8"
    )

    markdown = render_markdown(folder)

    assert artifact_filename("allocationView", "MVD::MatrixView") == (
        "diagram-matrix-allocationView.svg"
    )
    assert "![allocationView](diagrams/diagram-matrix-allocationView.svg)" in markdown
    assert "diagram-allocationView.svg" not in markdown


def test_action_flow_view_keeps_native_diagram_name() -> None:
    assert artifact_filename("processView", "ActionFlowView") == (
        "diagram-processView.svg"
    )


def test_quoted_expose_target_is_not_truncated() -> None:
    spec = parse_view_spec(
        """
        view traceView : GeneralView {
          expose OperationalContext::'integrate ADAS with vehicle platform';
        }
        """,
        "traceView",
    )

    assert spec is not None
    assert spec.exposes == [
        "OperationalContext::'integrate ADAS with vehicle platform'"
    ]


def test_view_explanation_uses_framed_concern_doc(tmp_path: Path) -> None:
    folder = tmp_path / "aebs"
    folder.mkdir()
    (folder / "model.sysml").write_text(
        """
        concern reviewConcern : Concern {
          doc /* Reviewers need the selected boundary visible. More detail. */
        }
        view reviewView {
          viewpoint selected : GeneralViewpoint { frame reviewConcern; }
        }
        """,
        encoding="utf-8",
    )

    markdown = render_markdown(folder)

    assert "# AEBS Views" in markdown
    assert "\n\nReviewers need the selected boundary visible.\n\n" in markdown
    assert "- **Concern:** `reviewConcern`\n" in markdown
    assert "More detail." not in markdown


def _concern_rows(markdown: str, view: str) -> list[str]:
    section = markdown.split(f"### `{view}`\n", 1)[1].split("\n##", 1)[0]
    return [line for line in section.splitlines() if line.startswith("- **Concern:")]


@pytest.mark.parametrize("view_id, viewpoint_id", [("", "<'VP-1'>"), ("<v>", "<vp>")])
def test_short_names_preserve_the_viewpoint_and_its_frames(view_id, viewpoint_id):
    spec = parse_view_spec(f"""
        view {view_id} reviewView {{
          viewpoint {viewpoint_id} selected : GeneralViewpoint {{ frame a; frame b; }}
        }}
    """, "reviewView")
    assert spec is not None
    assert (spec.viewpoint, spec.viewpoint_type) == ("selected", "GeneralViewpoint")
    assert list(spec.concerns) == ["a", "b"]


def test_multiple_concerns_keep_viewpoint_order_and_own_explanations(tmp_path: Path) -> None:
    (tmp_path / "context.sysml").write_text(
        """
        package Context {
          concern pathConcern : Concern {
            doc /* motionInScope, path part. Drivers need to see the route. More detail. */
          }
        }
        """, encoding="utf-8",
    )
    (tmp_path / "review.sysml").write_text(
        """
        package Review {
          private import Context::pathConcern;
          // concern stopConcern : Concern { doc /* Not the explanation. */ }
          concern stopConcern : Concern {
            subject;
            doc /* Riders need a safe stop. More detail. */
          }
          view reviewView {
            viewpoint selected : GeneralViewpoint {
              doc /* frame noteConcern; */
              // frame unusedConcern;
              attribute label = "frame labelConcern;";
              frame stopConcern;
              frame pathConcern;
              frame stopConcern;
              frame concern alertConcern : Concern { doc /* Drivers need a warning. */ }
            }
            view nested :> columnViews {
              viewpoint other : GeneralViewpoint { frame nestedConcern; }
            }
          }
        }
        """, encoding="utf-8",
    )

    markdown = render_markdown(tmp_path)

    assert _concern_rows(markdown, "reviewView") == [
        "- **Concern:** `stopConcern` — Riders need a safe stop.",
        "- **Concern:** `pathConcern` — Drivers need to see the route.",
        "- **Concern:** `alertConcern` — Drivers need a warning.",
    ]


@pytest.mark.parametrize(("view", "expected"), [
    ("aebsAssuranceStakeholderNeedsView", [
        ("aebsAssuranceStakeholderNeedsConcern", "verification and validation planning"),
        ("productLineCapabilityClassificationConcern", "distinguish common behavior from deferred choices"),
        ("regulatoryScopeWithoutComplianceClaimConcern", "regulatory source and limits without a compliance claim"),
    ]),
    ("aebsVisualizationBoundaryAssuranceView", [
        ("visualizationProvenanceConcern", "distinguish the test instrument from a product feature"),
        ("visualizationBoundaryConcern", "which sources the instrument observes without commanding them"),
        ("predecessorIndependenceConcern", "keep INC-MW-010 closed"),
    ]),
])
def test_aebs_assurance_view_explains_each_frame(view, expected) -> None:
    folder = ROOT / "textual-notation-of-model/packages/shared-assets/verification"
    rows = _concern_rows(render_markdown(folder), view)
    assert [row.split("`")[1] for row in rows] == [name for name, _ in expected]
    for row, (_, explanation) in zip(rows, expected):
        assert explanation in row


def test_driving_assurance_views_keep_their_imported_concern_explanations() -> None:
    packages = ROOT / "textual-notation-of-model/packages"
    verification = render_markdown(packages / "shared-assets/verification")
    adas = render_markdown(packages / "shared-assets/adas-ad")
    for view, expected in (
        ("closedLoopDrivingAssuranceView", {
            "timeDomainHonestyConcern": "each timing claim to name its time domain",
            "reproducibleClosedLoopEvidenceConcern": "evidence another engineer can rerun",
        }),
        ("driverAssistanceAssuranceView", {
            "candidateVerdictConcern": (
                "a verdict for each requirement and scenario, including an explicit "
                "inconclusive result when evidence is insufficient."
            ),
        }),
    ):
        rows = _concern_rows(verification, view)
        for name, phrase in expected.items():
            [row] = [line for line in rows if f"`{name}`" in line]
            needs_view = view.removesuffix("AssuranceView") + "NeedsView"
            assert phrase in row and row in _concern_rows(adas, needs_view), row
    rows = _concern_rows(adas, "driverAssistanceRequirementsView")
    [criteria] = [line for line in rows if "`vehicleTargetCriteriaConcern`" in line]
    assert "each criterion for a vehicle target" in criteria and "no statement about compliance" in criteria
    assert criteria.endswith("traced to UNECE R152; simulation makes no statement about compliance or type approval.")


@pytest.mark.parametrize("view, concern, purpose", [
    ("closedLoopDrivingOperationalStoryView", "drivenAlongTheRouteConcern",
     "Vehicle occupants need the vehicle to take them along the route"),
    ("driverAssistanceOperationalStoryView", "vehicleTargetResponseConcern",
     "Vehicle occupants and road users need the vehicle to warn its driver and brake"),
])
def test_driving_story_keeps_the_framing_concern_explanation(view, concern, purpose) -> None:
    packages = ROOT / "textual-notation-of-model/packages"
    stories = render_markdown(packages / "shared-assets/adas-ad")
    configured = render_markdown(packages / "features/driving")
    [row] = [line for line in _concern_rows(stories, view) if f"`{concern}`" in line]
    assert purpose in row and row not in configured.splitlines(), row
    assert "IncrementFramingViewpoint" not in stories and "IncrementFramingViewpoint" not in configured


def test_odd_single_concern_views_keep_the_monitor_questions() -> None:
    model = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
    markdown = render_markdown(model)
    for view, question in (
        ("oddMonitoringSystemProcessView", "who supplies observations"),
        ("oddMonitoringStateTableView", "distinguish nominal compliance"),
        ("oddMonitoringPhysicalStructureView", "physical and software elements realize the monitor"),
        ("oddMonitoringPhysicalInternalExchangeView", "engagement gates and fallback triggers over Eclipse S-CORE"),
    ):
        [_, body] = markdown.split(f"### `{view}`\n\n")
        assert question in body.split("\n", 1)[0], view


def test_odd_story_and_state_table_keep_the_framing_questions() -> None:
    packages = ROOT / "textual-notation-of-model/packages"
    adas = render_markdown(packages / "shared-assets/adas-ad")
    configured = render_markdown(packages / "features/odd")
    assert "oddMonitoringFramingView" not in configured
    for view, concern, purpose in (
        ("oddMonitoringOperationalStoryView", "oddHighwayAvailabilityConcern", "only inside its declared highway corridor"),
        ("oddOperationalStateTableView", "oddOperationalStateConcern", "which operational states govern highway operation"),
    ):
        assert f"### `{view}`" in adas
        [row] = [line for line in _concern_rows(adas, view) if f"`{concern}`" in line]
        assert purpose in row and row not in configured.splitlines(), row


def test_hmi_story_keeps_the_driver_question_from_framing() -> None:
    packages = ROOT / "textual-notation-of-model/packages"
    design = render_markdown(packages / "shared-assets/hmi")
    configured = render_markdown(packages / "features/hmi")
    assert "### `hmiDisplayOperationalStoryView`" in design
    [row] = [line for line in _concern_rows(design, "hmiDisplayOperationalStoryView")
             if "`hmiDriverSupervisionConcern`" in line]
    assert "what the driving application perceives" in row and "InScope" not in row, row
    assert "IncrementFramingViewpoint" not in configured and "hmiDisplayFramingView" not in configured


@pytest.mark.parametrize("domain, view, concern", [
    ("hmi", "hmiDisplayStateTableView", "hmiContentCurrencyConcern"),
    ("hmi", "hmiDisplayRendererPathView", "hmiRendererPathConcern"),
    ("hmi", "hmiDisplayNeedsView", "hmiContentVarianceConcern"),
    ("hmi", "hmiDisplayRequirementsView", "hmiDisplayVerdictConcern"),
    ("verification", "hmiDisplayAssuranceView", "hmiDisplayVerdictConcern"),
])
def test_shared_hmi_views_explain_their_framing_concern(domain, view, concern):
    packages = ROOT / "textual-notation-of-model/packages"
    system = (packages / "shared-assets/hmi/hmi_display_system.sysml").read_text(encoding="utf-8")
    doc = system.split(f"concern {concern} :", 1)[1].split("/*", 1)[1].split("*/", 1)[0]
    explanation = " ".join(" ".join(line.strip().lstrip("*").strip() for line in doc.splitlines()).split())
    explanation = explanation.split(". ", 1)[0].rstrip(".") + "."
    markdown = render_markdown(packages / "shared-assets" / domain)
    if view in {"hmiDisplayNeedsView", "hmiDisplayRequirementsView"}:
        assert f"- **Concern:** `{concern}` — {explanation}" in _concern_rows(markdown, view)
    else:
        assert f"### `{view}`\n\n{explanation}\n" in markdown


def test_relative_folder_keeps_named_import_explanations(tmp_path: Path, monkeypatch) -> None:
    context = tmp_path / "packages/features/route"
    review = tmp_path / "packages/shared-assets/verification"
    context.mkdir(parents=True)
    review.mkdir(parents=True)
    (context / "route.sysml").write_text(
        "package Route { concern limit { doc /* Check the speed. */ } }", encoding="utf-8",
    )
    (review / "review.sysml").write_text(
        "package Review { private import Route::limit; view checkView { frame limit; } }", encoding="utf-8",
    )
    expected = render_markdown(review)
    assert "Check the speed." in expected
    monkeypatch.chdir(review.parent)
    assert render_markdown(Path("verification")) == expected


@pytest.mark.parametrize("same_folder", [False, True])
def test_single_view_resolves_a_named_concern_before_and_after_a_move(tmp_path: Path, same_folder: bool) -> None:
    packages = tmp_path / "packages"
    review = packages / "shared-assets/verification"
    context = review if same_folder else packages / "features/route"
    context.mkdir(parents=True)
    review.mkdir(parents=True, exist_ok=True)
    provider = "package Route { concern limit { doc /* Check the speed. */ } }"
    (context / "route.sysml").write_text(provider, encoding="utf-8")
    (context / "other.sysml").write_text(
        "package Other { concern limit { doc /* Check the distance. */ } }", encoding="utf-8",
    )
    source = review / "review.sysml"

    def explanation(imports, second="frame local;"):
        source.write_text(
            "package Review { " + imports + " view checkView { frame limit; " + second + " } }",
            encoding="utf-8",
        )
        [(path, [view])] = collect_views(review)
        assert path == source
        return view.concerns["limit"]

    assert explanation("private import Route::limit;") == "Check the speed."
    assert explanation("private import Route::limit;", second="") == "Check the speed."
    assert explanation("private import Route::limit; //*\nprivate import Retired::limit;\n*/") == "Check the speed."
    assert explanation("private import Other::limit;") == "Check the distance."
    fallback = explanation("/* import Route::limit; */")
    assert fallback.startswith("Shows the model elements")
    if not same_folder:
        assert explanation("private import Route::*;") == fallback
    assert explanation("private import Route::limit; private import Other::limit;") == fallback
    assert explanation("private import Route::limit; private import Unknown::limit;") == fallback
    assert explanation("private import Route::limit; concern limit { doc /* Local. */ }") == "Local."
    nested = "package Hidden { concern limit { doc /* Wrong. */ } }"
    for imports in (
        "private import Unknown::limit; private import Route::limit;",
        "private import Route::limit; private import Unknown::limit;",
        "private import Unknown::limit;",
    ):
        assert explanation(imports + nested, second="") == fallback, imports
    (context / "duplicate.sysml").write_text(provider, encoding="utf-8")
    assert explanation("private import Route::limit;") == fallback
    assert explanation("private import Route::limit; " + nested, second="") == fallback


def test_named_provider_in_two_folders_is_ambiguous_even_next_to_the_view(tmp_path: Path) -> None:
    local = tmp_path / "packages/shared-assets/verification"
    remote = tmp_path / "packages/features/route"
    for folder, label in ((local, "Nearby"), (remote, "Elsewhere")):
        folder.mkdir(parents=True)
        (folder / "route.sysml").write_text(
            f"package Route {{ concern limit {{ doc /* {label}. */ }} }}", encoding="utf-8",
        )
    for declaration, expected in (
        ("", "Shows the model elements selected to address the limit concern."),
        ("concern limit { doc /* Local. */ }", "Local."),
    ):
        (local / "check.sysml").write_text(
            "package Review { private import Route::limit; " + declaration +
            " view checkView { frame limit; } view jointView { frame limit; frame other; } }",
            encoding="utf-8",
        )
        [(_, views)] = collect_views(local)
        assert [view.concerns["limit"] for view in views] == [expected, expected]


def test_each_view_uses_its_enclosing_package_imports(tmp_path: Path) -> None:
    (tmp_path / "providers.sysml").write_text(
        "package Road { concern limit { doc /* Speed. */ } }"
        "package Stop { concern limit { doc /* Distance. */ } }", encoding="utf-8",
    )
    (tmp_path / "views.sysml").write_text(
        "package Travel { private import Road::limit; view drive { frame limit; }"
        "  package Inner { private import Stop::limit; view slow { frame limit; } } }"
        "package Halt { private import Stop::limit; view stop { frame limit; frame other; } }",
        encoding="utf-8",
    )
    [(_, views)] = collect_views(tmp_path)
    assert [(view.name, view.concerns["limit"]) for view in views] == [
        ("drive", "Speed."), ("slow", "Distance."), ("stop", "Distance."),
    ]


@pytest.mark.parametrize("external", [False, True])
def test_duplicate_provider_in_one_file_has_no_winner(tmp_path: Path, external: bool) -> None:
    review = tmp_path / "packages/shared-assets/verification"
    provider = tmp_path / "packages/features/route" if external else review
    review.mkdir(parents=True)
    provider.mkdir(parents=True, exist_ok=True)
    (provider / "providers.sysml").write_text(
        "package Road { concern limit { doc /* Speed. */ } }"
        "package Road { concern limit { doc /* Distance. */ } }", encoding="utf-8",
    )
    (review / "views.sysml").write_text(
        "package Review { private import Road::limit; view drive { frame limit; } }", encoding="utf-8",
    )
    [(_, [view])] = collect_views(review)
    assert view.concerns["limit"].startswith("Shows the model elements")


def test_undocumented_local_member_shadows_import_and_nested_prose(tmp_path: Path) -> None:
    (tmp_path / "road.sysml").write_text(
        "package Road { concern limit { doc /* Speed. */ } }", encoding="utf-8",
    )
    (tmp_path / "views.sysml").write_text(
        "package Review { private import Road::limit; concern limit : C;"
        "  package Hidden { concern limit { doc /* Distance. */ } }"
        "  view alone { frame limit; } view joint { frame limit; frame other; } }", encoding="utf-8",
    )
    [(_, views)] = collect_views(tmp_path)
    assert len(views) == 2
    for view in views:
        assert view.concerns["limit"].startswith("Shows the model elements")


@pytest.mark.parametrize("nearby", ["documented", "duplicate", "missing-member"])
def test_relative_import_stops_at_nearest_package(tmp_path: Path, nearby: str) -> None:
    (tmp_path / "road.sysml").write_text(
        "package Road { concern limit { doc /* Speed. */ } }", encoding="utf-8",
    )
    provider = "package Road { concern limit { doc /* Distance. */ } }"
    if nearby == "duplicate":
        provider *= 2
    elif nearby == "missing-member":
        provider = "package Road {}"
    (tmp_path / "views.sysml").write_text(
        "package Travel { " + provider +
        " package Review { private import Road::limit; view check { frame limit; } } }",
        encoding="utf-8",
    )
    [(_, [view])] = collect_views(tmp_path)
    expected = "Distance." if nearby == "documented" else "Shows the model elements selected to address the limit concern."
    assert view.concerns["limit"] == expected


@pytest.mark.parametrize("second", ["", "frame other;"], ids=["single", "multiple"])
def test_inline_semicolon_concern_shadows_provider_and_local_member(tmp_path: Path, second: str) -> None:
    (tmp_path / "views.sysml").write_text(
        "package Road { concern limit { doc /* Speed. */ } }"
        "package Review { private import Road::limit; view check { viewpoint checkVP : V {"
        " frame concern limit : C; " + second + " } } view ordinary { frame limit; } }"
        "package Local { concern limit { doc /* Distance. */ }"
        " view localCheck { frame concern limit : C; " + second + " } }", encoding="utf-8",
    )
    [(_, [check, ordinary, local])] = collect_views(tmp_path)
    assert ordinary.concerns["limit"] == "Speed."
    for view in (check, local):
        assert view.concerns["limit"].startswith("Shows the model elements")


def _simulation_view_notes(view: str) -> str:
    folder = ROOT / "textual-notation-of-model/packages/shared-assets/verification"
    markdown = render_markdown(folder)
    entry = markdown.split(f"### `{view}`", 1)[1].split("\n##", 1)[0]
    return " ".join(line for line in entry.splitlines() if line.startswith("- **Presentation note:**"))


def test_candidate_structure_note_explains_repeated_port_rows() -> None:
    note = _simulation_view_notes("aebsSimulationPhysicalStructureView")
    assert "without their types" in note
    assert "same declared port" in note and "not additional interfaces" in note


def test_candidate_wiring_note_distinguishes_boundary_ports_from_connections() -> None:
    note = _simulation_view_notes("aebsSimulationPhysicalInternalExchangeView")
    assert "ten internal connections" in note
    assert "boundary ports" in note and "System 2" in note
    assert "`flow` statements" in note


def test_view_explanation_and_status_have_honest_fallbacks(tmp_path: Path) -> None:
    folder = tmp_path / "architecture"
    folder.mkdir()
    (folder / "model.sysml").write_text(
        """
        concern requirementTraceConcern : Concern { subject; }
        view traceView {
          viewpoint selected : GeneralViewpoint { frame requirementTraceConcern; }
        }
        """,
        encoding="utf-8",
    )

    markdown = render_markdown(folder)

    assert "Shows the requirement set and its trace links" in markdown
    assert "**Diagram status:** Not yet published in this folder." in markdown


def test_presentation_note_flags_svg_ellipsis(tmp_path: Path) -> None:
    folder = tmp_path / "models"
    diagrams = folder / "diagrams"
    diagrams.mkdir(parents=True)
    (folder / "model.sysml").write_text(
        "view structureView { render asTreeDiagram; }", encoding="utf-8"
    )
    (diagrams / "diagram-structureView.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><text>…</text></svg>',
        encoding="utf-8",
    )

    markdown = render_markdown(folder)

    assert "truncates at least one compartment" in markdown


def test_table_statement_note_reports_status_line_tables(tmp_path: Path) -> None:
    labels = [
        "ID",
        "Name",
        "Statement",
        "needExample",
        "StakeholderNeedCandidate, RequirementsManagementAttributeBase",
        "N-AEBS-009 draft System 2 need.",
        "reqExample",
        "FunctionalRequirementCandidate, RequirementCandidate",
        "REQ-AEBS-001 candidate.",
    ]

    notes = _table_statement_notes(labels)

    assert notes == [
        "Every Statement cell shows a short status line rather than the "
        "full need or requirement prose; the complete statements live in "
        "the source file and the viewer tooltips."
    ]
    assert _table_statement_notes(
        ["ID", "Name", "Statement", "needExample", "StakeholderNeedCandidate", "Platform engineers need the SDV product line to provide middleware integration."]
    ) == []


def test_anonymous_comment_boxes_get_attachment_note(tmp_path: Path) -> None:
    folder = tmp_path / "models"
    diagrams = folder / "diagrams"
    diagrams.mkdir(parents=True)
    (folder / "model.sysml").write_text(
        "view structureView { render asTreeDiagram; }", encoding="utf-8"
    )
    body = "".join(
        f'<text>«comment»</text><text>Section note {index}</text>'
        for index in range(4)
    )
    (diagrams / "diagram-structureView.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg">{body}</svg>',
        encoding="utf-8",
    )

    markdown = render_markdown(folder)

    assert (
        "anonymous «comment» boxes" in markdown
        and "does not attach them to the elements they annotate" in markdown
    )


def test_all_published_diagrams_match_current_view_sets() -> None:
    assert PUBLISHED_VIEW_FOLDERS, "the model declares no view"
    for folder in PUBLISHED_VIEW_FOLDERS:
        collected = collect_views(folder)
        expected = {
            artifact_filename(spec.name, spec.view_type)
            for _, views in collected
            for spec in views
            if spec.name not in DIAGRAM_PUBLICATION_GAPS
        }
        actual = {path.name for path in (folder / "diagrams").glob("*.svg")}

        assert actual == expected, folder


def test_committed_artifact_checker_detects_stale_content(tmp_path: Path) -> None:
    model = tmp_path / "models"
    tracked = model / "diagrams"
    generated = tmp_path / "generated"
    tracked.mkdir(parents=True)
    generated.mkdir()
    (model / "model.sysml").write_text(
        "view exampleView { render asTreeDiagram; }", encoding="utf-8"
    )
    expected = "diagram-exampleView.svg"
    (tracked / expected).write_text("<svg>old</svg>", encoding="utf-8")
    (generated / expected).write_text("<svg>new</svg>", encoding="utf-8")

    errors = check_committed_view_artifacts(model, generated)

    assert errors == [f"stale committed diagram content: {tracked / expected}"]


def test_committed_artifact_checker_allows_only_unrendered_gap(
    tmp_path: Path,
) -> None:
    model = tmp_path / "models"
    generated = tmp_path / "generated"
    model.mkdir()
    generated.mkdir()
    (model / "model.sysml").write_text(
        "view mappingView : MVD::MatrixView {}", encoding="utf-8"
    )
    expected = "diagram-matrix-mappingView.svg"

    assert check_committed_view_artifacts(
        model, generated, allowed_missing={expected}
    ) == []

    (generated / expected).write_text("<svg/>", encoding="utf-8")
    assert check_committed_view_artifacts(
        model, generated, allowed_missing={expected}
    ) == [f"missing committed diagram: {model / 'diagrams' / expected}"]


def test_committed_artifact_checker_allows_only_nonmaterialized_svg(
    tmp_path: Path,
) -> None:
    model = tmp_path / "models"
    generated = tmp_path / "generated"
    model.mkdir()
    generated.mkdir()
    (model / "model.sysml").write_text(
        "view emptyView { expose Package::*; }", encoding="utf-8"
    )
    expected = "diagram-emptyView.svg"
    generated_svg = generated / expected
    generated_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<text>«view» emptyView</text><text>expose Package::*</text></svg>',
        encoding="utf-8",
    )

    assert check_committed_view_artifacts(
        model, generated, allowed_nonmaterialized={expected}
    ) == []

    generated_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg">'
        '<text>«view» emptyView</text><text>«part» materialized</text></svg>',
        encoding="utf-8",
    )
    assert check_committed_view_artifacts(
        model, generated, allowed_nonmaterialized={expected}
    ) == [f"missing committed diagram: {model / 'diagrams' / expected}"]


def _published_views_step() -> str:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["syside-validation"]["steps"]
    matches = [s for s in steps if s.get("name") == "Check published view collections"]
    assert len(matches) == 1
    return matches[0]["run"]


def test_privileged_workflow_rejects_stale_committed_diagrams() -> None:
    step = _published_views_step()

    # The folders come from the model; no folder or allowance is named by hand.
    assert 'python scripts/list_view_folders.py "${model_paths[@]}"' in step
    for folder in PUBLISHED_VIEW_FOLDERS:
        assert folder.as_posix() not in step
    assert "--allow-" not in step
    # Each folder's VIEWS.md is committed and current, and its committed
    # diagrams match the fresh renders.
    assert 'python scripts/generate_view_index.py "${folder}"' in step
    assert 'git ls-files --error-unmatch -- "${folder}/VIEWS.md"' in step
    assert 'git diff --exit-code -- "${folder}/VIEWS.md"' in step
    assert 'python scripts/check_committed_view_artifacts.py "${folder}" diagrams' in step
    # A failing folder does not hide the others, and the step still fails.
    assert "|| true" not in step and "set +e" not in step
    assert step.rstrip().endswith('exit "${status}"')
    # A change to the derivation runs the licensed validation.
    triggers = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))[True]
    for event in ("pull_request", "push"):
        assert "scripts/list_view_folders.py" in triggers[event]["paths"], event


def test_publication_allowances_are_exactly_the_withheld_views() -> None:
    """A folder may leave a diagram uncommitted only for a view whose VIEWS.md
    entry says why it is withheld (DIAGRAM_PUBLICATION_GAPS), in that folder."""
    allowed = {
        (folder, name)
        for folder, kinds in PUBLICATION_ALLOWANCES.items()
        for kind, names in kinds.items()
        for name in names
    }
    withheld = {
        (folder.as_posix(), artifact_filename(spec.name, spec.view_type))
        for folder in PUBLISHED_VIEW_FOLDERS
        for _, views in collect_views(ROOT / folder)
        for spec in views
        if spec.name in DIAGRAM_PUBLICATION_GAPS
    }
    found = {
        spec.name
        for folder in PUBLISHED_VIEW_FOLDERS
        for _, views in collect_views(ROOT / folder)
        for spec in views
    }
    assert set(DIAGRAM_PUBLICATION_GAPS) <= found
    assert allowed == withheld
    for kinds in PUBLICATION_ALLOWANCES.values():
        assert set(kinds) <= {"missing", "nonmaterialized"}


def test_the_checker_command_applies_the_allowances_of_its_folder(monkeypatch) -> None:
    seen = {}

    def spy(model_folder, generated_folder, *, allowed_missing=None, allowed_nonmaterialized=None):
        seen[model_folder] = (allowed_missing, allowed_nonmaterialized)
        return []

    monkeypatch.setattr(committed_view_checker, "check_committed_view_artifacts", spy)
    for folder, kinds in PUBLICATION_ALLOWANCES.items():
        argv = [str(ROOT / folder), "diagrams", "--allow-missing", "diagram-extraView.svg"]
        assert committed_view_checker.main(argv) == 0
        assert seen[(ROOT / folder).resolve()] == (
            {*kinds.get("missing", ()), "diagram-extraView.svg"},
            set(kinds.get("nonmaterialized", ())),
        )
    other = next(f for f in PUBLISHED_VIEW_FOLDERS if f.as_posix() not in PUBLICATION_ALLOWANCES)
    assert committed_view_checker.main([str(ROOT / other), "diagrams"]) == 0
    assert seen[(ROOT / other).resolve()] == (set(), set())

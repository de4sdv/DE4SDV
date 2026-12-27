"""Each view of a live increment uses a viewpoint the method names for its phase.

Owner decision of 2026-11-04: one view per SAF question a phase answers, never
two forms of the same elements, and the views of a phase are the ones the
increment workflow's "Views per phase" list names. The list is the single
source: this test parses it from ``increment-workflow.md``, so the document and
the check cannot drift, and it refuses a second per-phase viewpoint selection
in the method documents.

A view's phase is the phase of the package that declares it, read from the
package name's suffix (``…FunctionalArchitecture`` is phase 6); the method's
authoring shapes name the packages that way, and a package that fits no known
suffix fails here so the mapping is extended deliberately. A package that
holds needs and requirements belongs to phases 4 and 5 and may use the
viewpoints of both.

The scope includes shared assets, configured driving and ODD subjects and the packages
that live charters list in ``expectedArtifacts``. The views the merged increments published before the
decision are pinned as the known deviations and left alone: retyping them would
reopen accepted phases for a method tidy-up. A new deviation fails; a pinned
one that disappears fails too, so the list stays honest. For the context and
storytelling conventions, also check the directly framed primary concern.
This checks the local authoring shape, not semantic resolution or whether
the view answers the question. Adequacy and omissions stay with review.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from odd_sources import original_source
from sysml_shapes import PACKAGE_RE as PACKAGE, verification_code

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "textual-notation-of-model" / "packages"
METHOD_DOCS = ROOT / "methodologies" / "sysmod-sysmlv2"
WORKFLOW = METHOD_DOCS / "increment-workflow.md"
SAF_CATALOGUE = PACKAGES / "methods" / "saf" / "SAF_Viewpoints.sysml"
DE4SDV_CATALOGUE = PACKAGES / "methods" / "de4sdv" / "de4sdv_method_concerns_and_viewpoints.sysml"

#: increment -> (file declaring the charter, charter name)
CHARTERS = {
    "INC-HMI-001": ("features/hmi/hmi_display_framing.sysml", "hmiDisplayCharter"),
}

#: package-name suffix -> the phases whose content the package holds
PACKAGE_PHASES = {
    "Framing": (0, 1),
    "OperationalContext": (2,),
    "CapabilityClassification": (3,),
    "FeatureClassification": (3,),
    "StakeholderNeeds": (4,),
    "NeedsRequirements": (4, 5),
    "Requirements": (5,),
    "FunctionalArchitecture": (6,),
    "LogicalArchitecture": (7,),
    "PhysicalSoftwareRealization": (8,),
    "PhysicalEERealization": (8,),
    "VariabilityConfiguration": (9,),
    "VerificationEvidence": (10,),
    "NominalEvidence": (10,),  # The retained AEBS scenario uses its original package name.
    "Verification": (10,),

}

#: (increment, view) -> (phases, viewpoint): views published before the decision
KNOWN_DEVIATIONS = {
    # Pre-policy views from baseline/pre-mbple-consolidation-2026-12:
    # aebs_increment_framing.sysml:104,112 (June) and
    # aebs_physical_software_realization.sysml:542 (July). Retain the published
    # names, viewpoints and concerns. The new delegation view is not exempt.
    ("shared-assets/verification", "aebsProductLineClassificationView"): (
        (4, 5), "ProductLineClassificationViewpoint"),
    ("shared-assets/verification", "aebsRegulatoryScopeView"): (
        (4, 5), "RegulatoryScopeViewpoint"),
    ("shared-assets/adas-ad", "aebsPhysicalSoftwareInterfaceView"): (
        (8,), "PhysicalInterfaceDefinitionViewpoint"),
    # The simulation views predate the phase policy. They were outside the charter walk.
    # Preserve the four exact exceptions, not a general allowance for verification.
    ("shared-assets/verification", "aebsSimulationPhysicalContextView"): (
        (8,), "PhysicalContextDefinitionViewpoint"),
    ("shared-assets/verification", "aebsSimulationPhysicalContextExchangeView"): (
        (8,), "PhysicalContextExchangeViewpoint"),
    ("shared-assets/verification", "aebsSimulationPhysicalExchangeTypeView"): (
        (8,), "PhysicalInterfaceDefinitionViewpoint"),
    ("shared-assets/verification", "aebsSimulationPhysicalInterfaceView"): (
        (8,), "PhysicalInterfaceDefinitionViewpoint"),
    ("shared-assets/adas-ad", "closedLoopDrivingRequirementsView"): ((4, 5), "SystemRequirementTraceabilityViewpoint"),
    ("shared-assets/adas-ad", "closedLoopDrivingRequirementVerificationView"): (
        (4, 5), "SystemRequirementTraceabilityViewpoint"),
    # phase 8 frames a phase 1 concern of the Physical domain whose view the list does not name yet: what the
    # physical system exchanges with the AAOS SDV guests (a method PR proposes the entry)
    ("shared-assets/adas-ad", "closedLoopDrivingPhysicalContextExchangeView"): (
        (8,), "PhysicalContextExchangeViewpoint"),
    ("shared-assets/verification", "aebsVisualizationRequirementTraceView"): ((4, 5), "SystemRequirementTraceabilityViewpoint"),
    ("shared-assets/verification", "aebsVisualizationFunctionStructureView"): ((6,), "SystemStructureDefinitionViewpoint"),
    ("shared-assets/verification", "aebsVisualizationFunctionInternalExchangeView"): ((6,), "SystemInternalExchangeViewpoint"),
    ("shared-assets/verification", "aebsVisualizationFunctionRequirementMappingView"): ((6,), "SystemFunctionMappingViewpoint"),
}

SECTION = "### Views per phase\n"
ENTRY = re.compile(r"^- \*\*(Phases? [\d and]+|View publication)\*\*", re.MULTILINE)
VIEW = re.compile(r"\bview\s+(?!def\b)(?:<'[^']+'>\s+)?(\w+)\b[^;{}]*\{")
VIEWPOINT = re.compile(r"\bviewpoint\s+(?:<'[^']+'>\s+)?\w+\s*:\s*([\w:]+)")
VIEWPOINT_NAME = re.compile(r"`(\w+Viewpoint)`")
DEFINITION = re.compile(r"\bviewpoint def (\w+)\b")

# DE4SDV authoring convention, not a general one-to-one rule for SAF.
CONTEXT_QUESTIONS = {
    "OperationalContextDefinitionViewpoint": "OperationalContextConcern",
    "SystemContextDefinitionViewpoint": "SystemContextConcern",
    "OperationalStoryViewpoint": "OperationalStoryConcern",
    "OperationalStateViewpoint": "OperationalStateConcern",
    "PhysicalContextDefinitionViewpoint": "PhysicalContextConcern",
}


def _body(text: str, open_brace: int) -> str:
    depth, index = 1, open_brace + 1
    while depth and index < len(text):
        depth += {"{": 1, "}": -1}.get(text[index], 0)
        index += 1
    assert depth == 0, "unbalanced braces"
    return text[open_brace + 1:index - 1]


def _package_files() -> dict[str, list[Path]]:
    files: dict[str, list[Path]] = {}
    for path in PACKAGES.rglob("*.sysml"):
        for name in PACKAGE.findall(_code(path)):
            files.setdefault(name, []).append(path)
    return files


def _expected_artifacts(charter_file: str, charter: str) -> list[str]:
    text = (PACKAGES / charter_file).read_text(encoding="utf-8")
    declaration = re.search(rf"\b{charter}\b[^;{{]*\{{", text)
    assert declaration, f"charter {charter} not found in {charter_file}"
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", _body(text, declaration.end() - 1), re.DOTALL)
    assert artifacts, f"charter {charter} lists no expectedArtifacts"
    return re.findall(r'"(\w+)"', artifacts.group(1))


def _phases_of(package: str) -> tuple[int, ...]:
    # the longest matching suffix decides: ``…NeedsRequirements`` holds phases 4 and 5, not phase 5 alone
    matches = sorted((suffix for suffix in PACKAGE_PHASES if package.endswith(suffix)), key=len)
    assert matches, f"{package} fits no known package suffix; extend PACKAGE_PHASES"
    return PACKAGE_PHASES[matches[-1]]


def _section() -> str:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert text.count(SECTION) == 1, "increment-workflow.md carries exactly one 'Views per phase' section"
    return re.split(r"\n#{2,3} ", text.split(SECTION, 1)[1], 1)[0]


def _canonical_list() -> dict[int, set[str]]:
    """Phase -> the viewpoint definitions the workflow's list names for it."""
    section = _section()
    entries = ENTRY.split(section)[1:]
    canonical: dict[int, set[str]] = {}
    for header, body in zip(entries[::2], entries[1::2]):
        names = set(VIEWPOINT_NAME.findall(body.split("\n- ", 1)[0]))
        if header == "View publication":
            # Stage 4 dual-mode mapping: View publication supersedes legacy Phase 11 views.
            assert 11 not in canonical, "phase 11 appears twice in the list"
            canonical[11] = names
            continue
        phases = [int(number) for number in re.findall(r"\d+", header)]
        for phase in phases:
            assert phase not in canonical, f"phase {phase} appears twice in the list"
            canonical[phase] = names
        # Stage 4 dual-mode mapping: legacy packages/features/ Phase 0 framing shares Phase 1's view.
        if phases == [1] and 0 not in canonical:
            canonical[0] = names
    assert sorted(canonical) == list(range(12)), sorted(canonical)
    return canonical


def _code(path: Path) -> str:
    return re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', " ", path.read_text(encoding="utf-8"), flags=re.S)


def _direct(text: str) -> str:
    """Keep member headers but not declarations or frames nested in other members."""
    while "{" in text:
        text, count = re.subn(r"\{[^{}]*\}", ";", text)
        assert count, "unbalanced braces"
    return text


def _top_level_mask(text: str) -> str:
    """Blank brace bodies while keeping offsets aligned so regexes see direct members only."""
    out: list[str] = []
    depth = 0
    for ch in text:
        if ch == "{":
            out.append("{" if depth == 0 else " ")
            depth += 1
        elif ch == "}":
            depth -= 1
            assert depth >= 0, "unbalanced braces"
            out.append("}" if depth == 0 else " ")
        else:
            out.append(ch if depth == 0 else " ")
    assert depth == 0, "unbalanced braces"
    return "".join(out)


def _check_question(package: str, members: str, view: str, body: str, qualified: str) -> None:
    """The selected viewpoint itself must frame a matching local concern; extra frames are fine."""
    name = qualified.split("::")[-1]
    if name not in CONTEXT_QUESTIONS:
        return
    expected = CONTEXT_QUESTIONS[name]
    assert qualified in {name, f"SAF_Viewpoints::{name}"}, (view, qualified)
    vp = re.search(rf"\bviewpoint\s+(?:<'[^']+'>\s+)?\w+\s*:\s*{re.escape(qualified)}\s*\{{", _top_level_mask(body))
    assert vp and VIEWPOINT.findall(_direct(body)) == [qualified], (view, qualified)
    frames = set(re.findall(r"\bframe\s+([\w:]+)\s*;", _direct(_body(body, vp.end() - 1))))

    local = re.findall(rf"\bconcern\s+(?:<'[^']+'>\s+)?(\w+)\s*:\s*(?:SAF_Viewpoints::)?{expected}\b(?!:)", members)
    assert any({key, f"{package}::{key}"} & frames for key in local), (
        f"{package}::{view}: {name} must frame a local {expected}; found frames {sorted(frames)}")


def _file_views(path: Path):
    """Use the enclosing package, not the last package header before a view."""
    yield from _views_in_code(_code(path), path)


def _views_in_code(text: str, path: Path):
    for owner in PACKAGE.finditer(text):
        content = _body(text, owner.end() - 1)
        masked = _top_level_mask(content)
        members = _direct(content)
        for match in VIEW.finditer(masked):
            body = _body(content, match.end() - 1)
            names = VIEWPOINT.findall(_direct(body))
            assert len(names) == 1, (path, match[1], names)
            _check_question(owner[1], members, match[1], body, names[0])
            yield owner[1], match[1], names[0].split("::")[-1]


def _views() -> list[tuple[str, str, tuple[int, ...], str, str]]:
    package_files = _package_files()
    found = []
    for increment, (charter_file, charter) in CHARTERS.items():
        for package in _expected_artifacts(charter_file, charter):
            phases = _phases_of(package)
            paths = package_files.get(package, [])
            assert len(paths) == 1, f"{package} is declared in {len(paths)} files"
            for owner, view, viewpoint in _file_views(paths[0]):
                assert owner == package, (paths[0], view, owner, package)
                found.append((increment, package, phases, view, viewpoint))
    # These configured subjects are not yet replaced by unified product models.
    for folder in ("features/driving", "features/odd"):
        for path in sorted((PACKAGES / folder).glob("*.sysml")):
            for package, view, viewpoint in _file_views(path):
                assert package_files[package] == [path]
                found.append((folder, package, _phases_of(package), view, viewpoint))
    # Living domains have no charter. Enumerate source files independently of
    # the package suffix map so that a new, unclassified view cannot vanish.
    root = PACKAGES / "shared-assets"
    for path in sorted(root.rglob("*.sysml")):
        domain = path.relative_to(root).parts[0]
        for package, view, viewpoint in _file_views(path):
            # The vehicle integration and cross-discipline sensing views are not
            # additional physical realization disciplines.
            if package in {
                "DE4SDV_VehiclePhysicalArchitecture", "DE4SDV_VehicleSensingBoundary",
                "DE4SDV_AEBSSimulationDeployment",  # Two-system bench context, not a third discipline.
            }:
                phases = (8,)
            elif package in {"DE4SDV_AEBSExecutionEnvironment", "DE4SDV_AEBSVisualizationAssurance"}:
                phases = (10,)  # Assurance for the maintained host or the observation instrument.
            else:
                phases = _phases_of(package)
            found.append((f"shared-assets/{domain}", package, phases, view, viewpoint))
    return found


CANONICAL = _canonical_list()


@pytest.fixture(scope="module")
def live_views():
    return _views()


def _trial_views(tmp_path, monkeypatch, folder, text):
    """Use the real living-view discovery path with no charter or repository fixtures."""
    target = tmp_path / "shared-assets" / folder / "trial.sysml"
    target.parent.mkdir(parents=True)
    target.write_text(f"package TrialOperationalContext {{\n{text}\n}}", encoding="utf-8")
    monkeypatch.setitem(globals(), "PACKAGES", tmp_path)
    monkeypatch.setitem(globals(), "CHARTERS", {})
    return [(name, viewpoint) for _, _, _, name, viewpoint in _views()]


@pytest.mark.parametrize("folder", ["vehicle", "subsystem", "component"])
def test_context_questions_can_coexist_at_any_depth(tmp_path, monkeypatch, folder):
    text = """
    concern situation : OperationalContextConcern { subject; }
    concern boundary : SAF_Viewpoints::SystemContextConcern { subject; }
    view situationView {
      viewpoint vp : SAF_Viewpoints::OperationalContextDefinitionViewpoint { frame situation; }
    }
    view boundaryView {
      viewpoint vp : SystemContextDefinitionViewpoint { frame TrialOperationalContext::boundary; }
    }
    """
    assert _trial_views(tmp_path, monkeypatch, folder, text) == [
        ("situationView", "OperationalContextDefinitionViewpoint"),
        ("boundaryView", "SystemContextDefinitionViewpoint"),
    ]


@pytest.mark.parametrize("bad_frame", [
    "frame boundary;",                         # different SAF domain
    "frame story;",                            # same domain and aspect, different question
    "frame Elsewhere::situation;",             # a homonym is not the local concern
    "/* frame situation; */ frame unknown;",   # documentation is not a frame
    "part decoy { frame situation; }",         # not owned by this viewpoint
])
def test_wrong_question_cannot_borrow_a_matching_frame(tmp_path, monkeypatch, bad_frame):
    text = """
    concern situation : OperationalContextConcern { subject; }
    concern boundary : SystemContextConcern { subject; }
    concern story : OperationalStoryConcern { subject; }
    view wrong {
      viewpoint vp : OperationalContextDefinitionViewpoint { BAD_FRAME }
    }
    view other {
      viewpoint vp : OperationalContextDefinitionViewpoint { frame situation; }
    }
    """
    with pytest.raises(AssertionError, match=r"wrong.*OperationalContextConcern"):
        _trial_views(tmp_path, monkeypatch, "vehicle", text.replace("BAD_FRAME", bad_frame))


def test_context_policy_is_shared_by_the_method_and_the_authoring_guide():
    kernel = (PACKAGES / "methods/de4sdv/de4sdv_increment_workflow.sysml").read_text(encoding="utf-8")
    step = kernel.split("action def SpecifyOperationalContext :>", 1)[1].split("*/", 1)[0]
    for source in (step.replace("*", " "), _section(),
                   (ROOT / "docs/guides/drive-an-increment-with-the-method-tools.md").read_text(encoding="utf-8")):
        assert "Choose the viewpoint by the concern, not the decomposition level." in " ".join(source.split())


def test_context_guard_rejects_a_frame_borrowed_from_a_closed_package(tmp_path, monkeypatch):
    text = """
    package DecoyOperationalContext { concern sameName : OperationalContextConcern { subject; } }
    concern sameName : OperationalStoryConcern { subject; }
    view wrong {
      viewpoint vp : OperationalContextDefinitionViewpoint { frame sameName; }
    }
    """
    with pytest.raises(AssertionError, match=r"wrong.*OperationalContextConcern"):
        _trial_views(tmp_path, monkeypatch, "vehicle", text)


def test_context_guard_handles_short_names_and_nested_sub_views(tmp_path, monkeypatch):
    text = """
    concern <'C-1'> situation : OperationalContextConcern { subject; }
    view <'V-1'> outer : TVD::TableView {
      viewpoint <'VP-1'> vp : OperationalContextDefinitionViewpoint { frame situation; }
      view col : TVD::ColumnView {}
    }
    view specialized :> BaseView {
      viewpoint vp : OperationalContextDefinitionViewpoint { frame situation; }
    }
    """
    assert _trial_views(tmp_path, monkeypatch, "vehicle", text) == [
        ("outer", "OperationalContextDefinitionViewpoint"),
        ("specialized", "OperationalContextDefinitionViewpoint"),
    ]


@pytest.mark.parametrize("header", [
    "view <'V-2'> badView",
    "view badView :> BaseView",
])
def test_context_guard_checks_short_named_and_specializing_views(tmp_path, monkeypatch, header):
    text = f"""
    concern boundary : SystemContextConcern {{ subject; }}
    {header} {{
      viewpoint vp : OperationalContextDefinitionViewpoint {{ frame boundary; }}
    }}
    """
    with pytest.raises(AssertionError, match=r"badView.*OperationalContextConcern"):
        _trial_views(tmp_path, monkeypatch, "vehicle", text)


def test_the_list_names_only_defined_viewpoints_and_marks_the_de4sdv_ones():
    text = _section()
    saf = set(DEFINITION.findall(SAF_CATALOGUE.read_text(encoding="utf-8")))
    de4sdv = set(DEFINITION.findall(DE4SDV_CATALOGUE.read_text(encoding="utf-8")))
    for name in VIEWPOINT_NAME.findall(text):
        assert name in saf or name in de4sdv, f"{name} is defined in no catalogue"
        marked = re.search(rf"`{name}`\s*\(DE4SDV\)", text) is not None
        assert marked == (name in de4sdv), f"{name}: a DE4SDV viewpoint is marked (DE4SDV), an SAF one is not"


def test_the_list_lives_in_the_workflow_only():
    for path in METHOD_DOCS.rglob("*.md"):
        if path != WORKFLOW:
            assert SECTION not in path.read_text(encoding="utf-8"), f"{path.name} repeats the section"
    assert "## Viewpoint flow per phase" not in (METHOD_DOCS / "process-mapping.md").read_text(encoding="utf-8")
    assert "## AEBS pilot viewpoint selection" not in (METHOD_DOCS / "saf-viewpoint-map.md").read_text(encoding="utf-8")


def test_context_crosswalk_matches_the_catalogue_and_phase_choices():
    text = (METHOD_DOCS / "saf-viewpoint-map.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `(\w+Viewpoint)` \| `(\w+Concern)` \| (\w+) \| (.*?) \|$", text, re.M)
    assert len(rows) == 5
    assert {row[0] for row in rows} == CANONICAL[2] | {"PhysicalContextDefinitionViewpoint"}
    assert {row[0]: row[1] for row in rows} == CONTEXT_QUESTIONS
    catalogue = SAF_CATALOGUE.read_text(encoding="utf-8")
    for viewpoint, concern, domain, aspect in rows:
        assert f"concern def {concern} :> {domain}DomainConcern" in catalogue
        declaration = f"viewpoint def {viewpoint} :> {domain}DomainViewpoint {{"
        assert declaration in catalogue
        body = _body(catalogue, catalogue.index(declaration) + len(declaration) - 1)
        assert re.findall(r"\* Aspect: (.+)", body) == [aspect]


def test_phase_6_names_the_five_views_and_phase_11_none():
    assert CANONICAL[2] == {
        "OperationalContextDefinitionViewpoint",
        "SystemContextDefinitionViewpoint",
        "OperationalStoryViewpoint",
        "OperationalStateViewpoint",
    }
    assert CANONICAL[6] == {
        "SystemFunctionalBreakdownStructureViewpoint", "SystemProcessViewpoint", "SystemStateViewpoint",
        "SystemInterfaceDefinitionViewpoint", "SystemRequirementTraceabilityViewpoint"}
    assert CANONICAL[10] == {
        "VerificationCaseDefinitionViewpoint", "ArgumentationAssuranceViewpoint"}
    assert CANONICAL[11] == set()


def test_phase_10_verification_case_table_concern_names_engineers():
    catalogue = DE4SDV_CATALOGUE.read_text(encoding="utf-8")
    concern = re.search(
        r"concern def VerificationCaseDefinitionConcern\s*\{(.*?)\n  \}",
        catalogue,
        re.DOTALL,
    )
    assert concern, "VerificationCaseDefinitionConcern must be defined in DE4SDV_MethodViewpoints"
    doc_match = re.search(r"require constraint\s*\{\s*doc /\*(.*?)\*/", concern.group(1), re.DOTALL)
    assert doc_match, "VerificationCaseDefinitionConcern must carry a constraint doc"
    doc = " ".join(doc_match.group(1).replace("*", " ").split())
    assert doc.startswith("Verification engineers and systems engineers need")
    assert not doc.startswith("Reviewers need")


def test_phase_8_has_a_software_and_an_ee_realization():
    """Phase 8 has two kinds of realization package, and no third: no kind for mechanical elements until an increment
    has them inside its boundary (owner decision of 2026-11-19)."""
    assert {suffix for suffix, phases in PACKAGE_PHASES.items() if 8 in phases} == {
        "PhysicalSoftwareRealization", "PhysicalEERealization"}
    assert _phases_of("DE4SDV_VehicleNetworkPhysicalEERealization") == (8,)
    assert _phases_of("DE4SDV_AEBSPhysicalSoftwareRealization") == (8,)


def test_the_workflow_and_the_naming_conventions_state_both_realizations():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert " ".join(workflow.split()).count("Phase 8 has two kinds of realization package.") == 1
    phases = workflow.split("## Workflow phases\n", 1)[1].split(SECTION, 1)[0]
    flat = " ".join(phases.split())
    for sentence in (
        "Phase 8 has two kinds of realization package.",
        "In SAF, physical structure covers hardware, software, and mechanical elements within one physical domain.",
        "Both kinds divide Phase 8 content within that domain and use the Phase 8 views below.",
        "No kind exists for mechanical elements until an increment has them inside its boundary (owner decision of "
        "2026-11-19).",
    ):
        assert sentence in flat, sentence
    naming = (ROOT / "docs" / "naming" / "naming-conventions.md").read_text(encoding="utf-8")
    vocabulary = " ".join(naming.split("\n## 9. ", 1)[1].split("\n## 10. ", 1)[0].split())
    assert "| E/E realization | `*_physical_ee_realization.sysml` | `DE4SDV_*PhysicalEERealization` |" in vocabulary
    assert ("Phase 8 has two kinds of realization package: the software realization (the physical/software "
            "realization row) and the E/E realization. The increment workflow "
            "(`methodologies/sysmod-sysmlv2/increment-workflow.md`, \"Workflow phases\") states what each "
            "holds.") in vocabulary
    acronyms = " ".join(naming.split("\n## 3. Abbreviation policy\n", 1)[1].split("\n### Project-local", 1)[0].split())
    assert "E/E (identifier syntax: `EE`)" in acronyms


def test_living_views_are_covered_without_a_charter(live_views):
    live = {name: viewpoint for scope, _, _, name, viewpoint in live_views if scope.startswith("shared-assets/")}
    assert "eeVehicleNetworkOperationalContextView" in live
    assert live["eeVehicleNetworkOperationalContextView"] == "SystemContextDefinitionViewpoint"
    assert {"sensingBoundaryView", "vehicleLogicalStructureView", "vehiclePhysicalStructureView"} <= live.keys()
    assert live.get("vehicleOperationalContextView") == "OperationalContextDefinitionViewpoint"
    assert live.get("vehicleOperationalStoryView") == "OperationalStoryViewpoint"
    assert live.get("vehicleFunctionBreakdownView") == "SystemFunctionalBreakdownStructureViewpoint"
    assert live.get("driverAssistanceAssuranceView") == "ArgumentationAssuranceViewpoint"
    assert "closedLoopDrivingAssuranceView" in live
    assert live["closedLoopDrivingAssuranceView"] == "ArgumentationAssuranceViewpoint"
    assert live["aebsVisualizationBoundaryAssuranceView"] == "ArgumentationAssuranceViewpoint"
    assert sum(name.startswith("aebsVisualization") for name in live) == 16
    assert len(live) >= 24


def test_odd_views_keep_their_owners_phases_and_viewpoints(live_views):
    # Compare against the pre-consolidation packages, not two queries of the same living files.
    expected = []
    for suffix in ("operational_context", "needs_requirements", "functional_architecture", "logical_architecture",
                   "physical_software_realization", "variability_configuration", "verification_evidence"):
        stem = f"odd_monitoring_{suffix}"
        text = verification_code(original_source(stem))
        for package, name, viewpoint in _views_in_code(text, Path(f"{stem}.sysml")):
            phases = _phases_of(package)
            owner = {(9,): "features/odd", (10,): "shared-assets/verification"}.get(phases, "shared-assets/adas-ad")
            expected.append((owner, package, phases, name, viewpoint))
    assert len(expected) == len({row[3] for row in expected}) == 21
    actual = [row for row in live_views if row[1].startswith("DE4SDV_ODDMonitoring") or row[0] == "features/odd"]
    assert sorted(actual) == sorted(expected)


def test_every_live_view_has_a_viewpoint(live_views):
    assert [view for view in live_views if view[4] is None] == []
    assert len(live_views) >= 37


def _check_phase_viewpoints(live_views):
    deviations = {}
    owners = {}
    for increment, package, phases, view, viewpoint in live_views:
        key = (increment, view)
        if key in KNOWN_DEVIATIONS:
            assert key not in owners, f"duplicate pinned view {key}: {owners[key]} and {package}"
            owners[key] = package
        allowed = set().union(*(CANONICAL[phase] for phase in phases))
        if viewpoint not in allowed:
            deviations[key] = (phases, viewpoint)
    new = {key: value for key, value in deviations.items() if key not in KNOWN_DEVIATIONS}
    gone = {key: value for key, value in KNOWN_DEVIATIONS.items() if key not in deviations}
    assert not new, "\n".join(
        f"{increment}: {view} uses {viewpoint}, not a phase {'/'.join(map(str, phases))} viewpoint "
        f"({', '.join(sorted(set().union(*(CANONICAL[phase] for phase in phases))))})"
        for (increment, view), (phases, viewpoint) in sorted(new.items()))
    assert not gone, f"pinned deviations no longer present, remove them: {sorted(gone)}"
    assert deviations == KNOWN_DEVIATIONS


def test_views_use_the_viewpoints_of_their_phase_except_the_pinned_ones(live_views):
    _check_phase_viewpoints(live_views)


@pytest.mark.parametrize("name", ["closedLoopDrivingRequirementsView", "closedLoopDrivingRequirementVerificationView"])
def test_a_second_owner_cannot_reuse_a_pinned_view(live_views, name):
    duplicate = ("shared-assets/adas-ad", "DE4SDV_OtherNeedsRequirements", (4, 5), name,
                 "SystemRequirementTraceabilityViewpoint")
    with pytest.raises(AssertionError, match="duplicate pinned view"):
        _check_phase_viewpoints([*live_views, duplicate])


@pytest.mark.parametrize("increment", sorted(CHARTERS))
def test_each_live_increment_is_in_scope(increment, live_views):
    assert any(view[0] == increment for view in live_views)


@pytest.mark.parametrize("prefix", ["closedLoopDriving", "driverAssistance"])
def test_driving_views_keep_the_boundary_and_the_configured_subject_separate(live_views, prefix):
    stem = "DE4SDV_" + prefix[0].upper() + prefix[1:]
    actual = [(scope, package, phases, name) for scope, package, phases, name, _ in live_views
              if package in {stem + "System", stem + "VariabilityConfiguration"}]
    assert sorted(actual) == sorted([
        ("features/driving", stem + "VariabilityConfiguration", (9,), prefix + "ProductLineConfigurationView"),
        ("features/driving", stem + "VariabilityConfiguration", (9,), prefix + "ProductModelAssemblyView"),
    ])


# The domain's own viewpoints must cover its concerns. A separate assurance
# view shows what the evidence establishes, not what the candidate needs.
DRIVING_QUESTIONS = {
    "closed_loop_driving": ("closedLoopDriving", {
        "OperationalStoryView": {"drivenAlongTheRouteConcern"},
        "SCOREPathExchangeView": {"scoreCommandPathConcern", "checkpointCommandAuthorityConcern"},
        "PhysicalContextExchangeView": {"aaosObservationFidelityConcern", "checkpointCommandAuthorityConcern"},
        "RequirementFunctionMappingView": {"degradedInputBehaviorConcern"},
        "ModeDependenceTableView": {"degradedInputBehaviorConcern"},
        "NeedsView": {"timeDomainHonestyConcern", "reproducibleClosedLoopEvidenceConcern"},
    }),
    "driver_assistance": ("driverAssistance", {
        "OperationalStoryView": {"vehicleTargetResponseConcern"},
        "PhysicalLogicalMappingView": {"emergencyBrakingIndependenceConcern"},
        "SystemProcessView": {"driverWarningSequenceConcern"},
        "SCOREPathExchangeView": {"scoreCommandAndWarningPathConcern", "emergencyBrakingIndependenceConcern"},
        "RequirementsView": {"vehicleTargetCriteriaConcern"},
        "NeedsView": {"candidateVerdictConcern"},
    }),
}


@pytest.mark.parametrize("stem", DRIVING_QUESTIONS)
def test_driving_questions_are_framed_by_the_views_that_address_them(stem):
    prefix, expected = DRIVING_QUESTIONS[stem]
    adas = PACKAGES / "shared-assets/adas-ad"
    boundary = adas / f"{stem}_system.sysml"
    assert boundary.is_file(), f"{stem}: missing shared boundary"
    source = _code(boundary)
    package, = PACKAGE.findall(source)
    questions = set(re.findall(r"\bconcern\s+(\w+)\s*:", source))
    assert questions == set().union(*expected.values())
    limits = set(re.findall(r"\bitem\s+(\w+)\s*:\s*Increment(?:Gap|Assumption)\b", source))
    verification = PACKAGES / "shared-assets/verification"
    bench = _code(verification / f"{stem}_verification_evidence.sysml")
    bench_limits = ({"gapBoundedCloudCampaign"} if stem == "closed_loop_driving" else {
        "asmSimulatorPathUsable", "asmProcessorInferenceSufficient", "asmSimulatedConfigurationStandsIn"})
    assert limits.isdisjoint(bench_limits)
    assert bench_limits <= set(re.findall(r"\bitem\s+(\w+)\s*:\s*Increment(?:Gap|Assumption)\b", bench))
    assert len(limits | bench_limits) == (9 if stem == "closed_loop_driving" else 14)
    views = {}
    for folder in (adas, verification):
        for path in folder.glob(f"{stem}_*.sysml"):
            text = _code(path)
            for owner in PACKAGE.finditer(text):
                content = _body(text, owner.end() - 1)
                imports = _direct(content)
                for view in VIEW.finditer(_top_level_mask(content)):
                    assert view[1] not in views, view[1]
                    views[view[1]] = (folder, imports, _body(content, view.end() - 1))
    for suffix, wanted in {**expected, "AssuranceView": expected["NeedsView"]}.items():
        name = prefix + suffix
        assert name in views, name
        folder, imports, body = views[name]
        assert folder == (verification if suffix == "AssuranceView" else adas), name
        vp, = VIEWPOINT.finditer(_top_level_mask(body))
        frames = _direct(_body(body, body.index("{", vp.end())))
        framed = re.findall(r"\bframe\s+([\w:]+)\s*;", frames)
        assert not {f.split("::")[-1] for f in framed} & (limits | bench_limits), name
        for concern in wanted:
            assert framed.count(concern) == 1, (name, concern)
            assert f"private import {package}::{concern};" in imports, (name, concern)
        if suffix == "AssuranceView":
            exposed = re.findall(r"\bexpose\s+([\w:]+)\s*;", _direct(body))
            for item in bench_limits:
                assert exposed.count(item) == 1, item
            for item in limits:
                qualified = f"{package}::{item}"
                assert exposed.count(item) + exposed.count(qualified) == 1, item
                if item in exposed:
                    assert f"private import {qualified};" in imports, item


def test_hmi_design_views_keep_their_chartered_packages_and_phases(live_views):
    chartered = [(package, phases, name, viewpoint) for scope, package, phases, name, viewpoint in live_views
                 if scope == "INC-HMI-001" and phases not in {(0, 1), (9,), (10,)}]
    shared = [(package, phases, name, viewpoint) for scope, package, phases, name, viewpoint in live_views
              if scope == "shared-assets/hmi"]
    assert len(chartered) == len({row[2] for row in chartered}) == 16
    assert sorted(shared) == sorted(chartered)


def test_hmi_assurance_has_one_owner_visible_in_both_scopes(live_views):
    owners = [(scope, package, phases, viewpoint) for scope, package, phases, name, viewpoint in live_views
              if name == "hmiDisplayAssuranceView"]
    assert sorted(owners) == [
        (scope, "DE4SDV_HmiDisplayVerificationEvidence", (10,), "ArgumentationAssuranceViewpoint")
        for scope in ("INC-HMI-001", "shared-assets/verification")
    ]


@pytest.mark.parametrize("prefix", ["closedLoopDriving", "driverAssistance"])
def test_adas_publishes_the_driving_function_and_logical_views(live_views, prefix):
    for phase in (6, 7):
        views = [(name, viewpoint) for scope, _, phases, name, viewpoint in live_views
                 if scope == "shared-assets/adas-ad" and phases == (phase,) and name.startswith(prefix)]
        assert len(views) == len({name for name, _ in views}) == len(CANONICAL[phase])
        assert {viewpoint for _, viewpoint in views} == CANONICAL[phase]


@pytest.mark.parametrize("prefix", ["closedLoopDriving", "driverAssistance"])
def test_adas_publishes_both_operational_views_of_each_driving_system(live_views, prefix):
    owner = "DE4SDV_" + prefix[0].upper() + prefix[1:] + "OperationalContext"
    views = [(name, viewpoint) for scope, package, phases, name, viewpoint in live_views
             if scope == "shared-assets/adas-ad" and package == owner and phases == (2,)]
    assert sorted(views) == [
        (prefix + "OperationalContextView", "OperationalContextDefinitionViewpoint"),
        (prefix + "OperationalStoryView", "OperationalStoryViewpoint"),
    ]


@pytest.mark.parametrize("prefix", ["closedLoopDriving", "driverAssistance"])
def test_adas_classification_view_belongs_to_its_driving_candidate(live_views, prefix):
    owner = "DE4SDV_" + prefix[0].upper() + prefix[1:] + "CapabilityClassification"
    views = [(package, phases, viewpoint) for scope, package, phases, name, viewpoint in live_views
             if scope == "shared-assets/adas-ad" and name == prefix + "ClassificationView"]
    assert views == [(owner, (3,), "ProductLineClassificationViewpoint")]


def test_adas_publishes_the_closed_loop_driving_needs_and_requirements(live_views):
    views = [(phases, name, viewpoint) for scope, package, phases, name, viewpoint in live_views
             if scope == "shared-assets/adas-ad" and package == "DE4SDV_ClosedLoopDrivingNeedsRequirements"]
    assert sorted(views) == [
        ((4, 5), "closedLoopDrivingNeedValidationView", "StakeholderRequirementDefinitionViewpoint"),
        ((4, 5), "closedLoopDrivingNeedsView", "StakeholderRequirementDefinitionViewpoint"),
        ((4, 5), "closedLoopDrivingRequirementVerificationView", "SystemRequirementTraceabilityViewpoint"),
        ((4, 5), "closedLoopDrivingRequirementsView", "SystemRequirementTraceabilityViewpoint"),
    ]


def test_adas_publishes_the_driver_assistance_needs_and_requirements(live_views):
    views = [(phases, name, viewpoint) for scope, package, phases, name, viewpoint in live_views
             if scope == "shared-assets/adas-ad" and package == "DE4SDV_DriverAssistanceNeedsRequirements"]
    assert sorted(views) == [
        ((4, 5), "driverAssistanceNeedValidationView", "StakeholderRequirementDefinitionViewpoint"),
        ((4, 5), "driverAssistanceNeedsView", "StakeholderRequirementDefinitionViewpoint"),
        ((4, 5), "driverAssistanceRequirementsView", "SystemRequirementDefinitionViewpoint"),
    ]


@pytest.mark.parametrize("stem, prefix", [("ClosedLoopDriving", "closedLoopDriving"),
                                          ("DriverAssistance", "driverAssistance")])
def test_adas_publishes_the_driving_physical_views(live_views, stem, prefix):
    owner = f"DE4SDV_{stem}PhysicalSoftwareRealization"
    views = [(phases, name, viewpoint) for scope, package, phases, name, viewpoint in live_views
             if scope == "shared-assets/adas-ad" and package == owner]
    expected = [
        ((8,), prefix + "PhysicalLogicalMappingView", "PhysicalLogicalMappingViewpoint"),
        ((8,), prefix + "PhysicalStructureView", "PhysicalStructureDefinitionViewpoint"),
        ((8,), prefix + "SCOREPathExchangeView", "PhysicalInternalExchangeViewpoint"),
    ]
    if stem == "ClosedLoopDriving":
        expected.append(((8,), prefix + "PhysicalContextExchangeView", "PhysicalContextExchangeViewpoint"))
    assert sorted(views) == sorted(expected)
    adas = PACKAGES / "shared-assets/adas-ad"
    for _, name, _ in expected:
        kind = "matrix-" if name.endswith("MappingView") else ""
        diagram = f"diagrams/diagram-{kind}{name}.svg"
        assert (adas / diagram).is_file()
        assert not (PACKAGES / "features/driving" / diagram).exists()
        assert diagram in (adas / "VIEWS.md").read_text(encoding="utf-8")

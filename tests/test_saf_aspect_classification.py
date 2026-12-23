from pathlib import Path
import re
import sys

from scripts.generate_view_index import parse_view_spec

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_saf_domains import DOMAIN_VIEWPOINT_ROOTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SAF_FILE = ROOT / "textual-notation-of-model/packages/methods/saf/SAF_Viewpoints.sysml"
DE4SDV_VIEWPOINTS_FILE = (
    ROOT / "textual-notation-of-model/packages/methods/de4sdv/de4sdv_method_concerns_and_viewpoints.sysml"
)
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
ARCH_DIR = ROOT / "textual-notation-of-model/packages/architecture"
SHARED_ASSETS_DIR = ROOT / "textual-notation-of-model/packages/shared-assets"

#: The aspect columns of the SAF grid. A domain label is not an aspect: the SAF
#: Development Domain's viewpoints sit in the aspect columns like every other
#: viewpoint's.
KNOWN_ASPECTS = {
    "Context & Exchange",
    "Taxonomy & Structure",
    "Process & Behavior",
    "Interaction & Collaboration",
    "Interface",
    "Requirement",
    "Safety & Security",
    "Traceability & Mapping",
}

#: Viewpoint definition -> its column in the SAF grid. The expected values are GfSE
#: SAF's own aspects, taken from the viewpoint data of the repository that builds
#: saf.gfse.org (the exact pins are in methodologies/sysmod-sysmlv2/upstream.md);
#: they are not read back from this catalogue, whose labels disagreed with SAF.
EXPECTED_ASPECTS = {
    "ArgumentationAssuranceViewpoint": "Taxonomy & Structure",
    "AssetIdentificationViewpoint": "Safety & Security",
    "CommonStandardsDefinitionViewpoint": "Taxonomy & Structure",
    "CommonTermsDefinitionViewpoint": "Taxonomy & Structure",
    "EATraceabilityViewpoint": "Traceability & Mapping",
    "FrameworkConceptDefinitionViewpoint": "Taxonomy & Structure",
    "FrameworkImplementationTraceabilityViewpoint": "Traceability & Mapping",
    "FrameworkStakeholderandConcernDefinitionViewpoint": "Taxonomy & Structure",
    "FrameworkStereotypeOverviewViewpoint": "Taxonomy & Structure",
    "FrameworkViewpointDefinitionViewpoint": "Taxonomy & Structure",
    "FrameworkViewpointImplementationViewpoint": "Taxonomy & Structure",
    "FrameworkViewpointOverviewViewpoint": "Taxonomy & Structure",
    "GridDefinitionViewpoint": "Taxonomy & Structure",
    "ImpactAnalysisViewpoint": "Safety & Security",
    "OperationalCapabilityDefinitionViewpoint": "Taxonomy & Structure",
    "OperationalCapabilityMappingViewpoint": "Traceability & Mapping",
    "OperationalContextDefinitionViewpoint": "Context & Exchange",
    "OperationalContextExchangeViewpoint": "Context & Exchange",
    "OperationalContextInteractionViewpoint": "Interaction & Collaboration",
    "OperationalExchangeTypeDefinitionViewpoint": "Taxonomy & Structure",
    "OperationalPerformerDefinitionViewpoint": "Taxonomy & Structure",
    "OperationalProcessMappingViewpoint": "Traceability & Mapping",
    "OperationalProcessViewpoint": "Process & Behavior",
    "OperationalStateViewpoint": "Process & Behavior",
    "OperationalStoryViewpoint": "Context & Exchange",
    "PhysicalContextDefinitionViewpoint": "Context & Exchange",
    "PhysicalContextExchangeViewpoint": "Context & Exchange",
    "PhysicalContextInteractionViewpoint": "Interaction & Collaboration",
    "PhysicalExchangeTypeDefinitionViewpoint": "Taxonomy & Structure",
    "PhysicalFunctionalMappingViewpoint": "Traceability & Mapping",
    "PhysicalInterfaceDefinitionViewpoint": "Interface",
    "PhysicalInternalExchangeViewpoint": "Interaction & Collaboration",
    "PhysicalInternalInteractionViewpoint": "Interaction & Collaboration",
    "PhysicalLogicalMappingViewpoint": "Traceability & Mapping",
    "PhysicalStructureDefinitionViewpoint": "Taxonomy & Structure",
    "SecurityContextViewpoint": "Safety & Security",
    "SecurityRiskAnalysisViewpoint": "Safety & Security",
    "StakeholderIdentificationViewpoint": "Taxonomy & Structure",
    "StakeholderRequirementDefinitionViewpoint": "Requirement",
    "SystemCapabilityDefinitionViewpoint": "Taxonomy & Structure",
    "SystemCapabilityMappingViewpoint": "Traceability & Mapping",
    "SystemContextDefinitionViewpoint": "Context & Exchange",
    "SystemContextExchangeViewpoint": "Context & Exchange",
    "SystemContextInteractionViewpoint": "Interaction & Collaboration",
    "SystemExchangeTypeDefinitionViewpoint": "Taxonomy & Structure",
    "SystemFunctionMappingViewpoint": "Traceability & Mapping",
    "SystemFunctionalBreakdownStructureViewpoint": "Taxonomy & Structure",
    "SystemFunctionalRefinementViewpoint": "Process & Behavior",
    "SystemInterfaceDefinitionViewpoint": "Interface",
    "SystemInternalExchangeViewpoint": "Interaction & Collaboration",
    "SystemInternalInteractionViewpoint": "Interaction & Collaboration",
    "SystemProcessViewpoint": "Process & Behavior",
    "SystemRequirementDefinitionViewpoint": "Requirement",
    "SystemRequirementTraceabilityViewpoint": "Traceability & Mapping",
    "SystemStateViewpoint": "Process & Behavior",
    "SystemStructureDefinitionViewpoint": "Taxonomy & Structure",
    "SystemUseCaseViewpoint": "Context & Exchange",
    "ThreatSzenarioViewpoint": "Safety & Security",
}


def _viewpoint_blocks(text: str):
    needle = "viewpoint def "
    idx = 0
    while True:
        start = text.find(needle, idx)
        if start == -1:
            return
        brace = text.find("{", start)
        depth = 0
        i = brace
        while i < len(text):
            ch = text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    yield text[start : i + 1]
                    idx = i + 1
                    break
            i += 1
        else:
            raise AssertionError(f"Unterminated viewpoint block starting at {start}")


def _aspect_from_block(block: str) -> str:
    match = re.search(r"\*\s+Aspect:\s*(.+?)\s*$", block, re.MULTILINE)
    assert match, f"Missing Aspect line in block:\n{block}"
    return match.group(1)


#: The abstract domain roots classify the catalogue's viewpoints by SAF domain; they are no SAF viewpoint, so
#: they sit in no grid column and carry no aspect.
DOMAIN_ROOTS = DOMAIN_VIEWPOINT_ROOTS


def test_every_viewpoint_has_known_aspect_annotation() -> None:
    text = SAF_FILE.read_text(encoding="utf-8")
    found = {}
    for block in _viewpoint_blocks(text):
        name = block.splitlines()[0].split()[2]
        if name in DOMAIN_ROOTS:
            continue
        aspect = _aspect_from_block(block)
        found[name] = aspect
        assert aspect in KNOWN_ASPECTS, f"Unexpected aspect {aspect!r} on {name}"

    assert found == EXPECTED_ASPECTS


def test_specific_viewpoint_aspect_assignments() -> None:
    text = SAF_FILE.read_text(encoding="utf-8")
    blocks = {block.splitlines()[0].split()[2]: block for block in _viewpoint_blocks(text)}

    assert _aspect_from_block(blocks["ArgumentationAssuranceViewpoint"]) == "Taxonomy & Structure"
    assert _aspect_from_block(blocks["PhysicalStructureDefinitionViewpoint"]) == "Taxonomy & Structure"
    assert _aspect_from_block(blocks["SystemFunctionalBreakdownStructureViewpoint"]) == "Taxonomy & Structure"
    assert _aspect_from_block(blocks["SystemInterfaceDefinitionViewpoint"]) == "Interface"
    assert _aspect_from_block(blocks["StakeholderRequirementDefinitionViewpoint"]) == "Requirement"
    assert _aspect_from_block(blocks["SystemStateViewpoint"]) == "Process & Behavior"


def _allowed_aspects_for_file(path: Path) -> set[str]:
    name = path.name.lower()
    allowed: set[str] = set()

    if any(token in name for token in ("verification", "evidence")):
        allowed.add("Traceability & Mapping")
    if any(token in name for token in ("physical", "structure", "stack")):
        allowed.add("Taxonomy & Structure")
    if any(token in name for token in ("deployment", "context")):
        allowed.add("Context & Exchange")

    # Mixed-domain AEBS models legitimately combine physical, deployment, and
    # interface/mapping viewpoints in the same file. Keep the check strict for
    # unrelated aspects while allowing the documented mixed-use cases.
    if "simulation_deployment" in name:
        allowed.update({"Taxonomy & Structure", "Interaction & Collaboration", "Traceability & Mapping"})
    if any(token in name for token in ("physical_software_realization", "physical_ee_realization")):
        allowed.update({"Interaction & Collaboration", "Traceability & Mapping"})

    return allowed


def _aspect_exempt_viewpoints(path: Path) -> set[str]:
    """Viewpoints whose SAF aspect lies outside the aspects a file's name suggests, where
    the file legitimately uses them: an operational state table alongside the context,
    the argumentation structure of a verification or
    evidence record (Argumentation Assurance) and the concrete interfaces of a physical or
    deployment file (Physical Interface Definition). Named one by one, so the exemption
    cannot cover a different viewpoint."""
    name = path.name.lower()
    exempt: set[str] = set()
    if name.endswith("_operational_context.sysml"):
        exempt.add("OperationalStateViewpoint")
    if any(token in name for token in ("verification", "evidence")):
        exempt.add("ArgumentationAssuranceViewpoint")
    if any(token in name for token in ("physical", "structure", "stack", "deployment")):
        exempt.add("PhysicalInterfaceDefinitionViewpoint")
    return exempt


def test_both_kinds_of_phase_8_realization_admit_the_same_viewpoints() -> None:
    """Phase 8 has a software and an E/E realization; a file of either kind admits the same viewpoint aspects and
    exemptions, so a view that passes in one kind of file passes in the other."""
    software = Path("x_physical_software_realization.sysml")
    ee = Path("x_physical_ee_realization.sysml")
    assert _allowed_aspects_for_file(ee) == _allowed_aspects_for_file(software)
    assert _aspect_exempt_viewpoints(ee) == _aspect_exempt_viewpoints(software)
    assert EXPECTED_ASPECTS["PhysicalLogicalMappingViewpoint"] in _allowed_aspects_for_file(ee)


def test_context_files_admit_the_operational_state_question_but_not_internal_modes() -> None:
    path = Path("x_operational_context.sysml")
    assert EXPECTED_ASPECTS["OperationalStateViewpoint"] == EXPECTED_ASPECTS["SystemStateViewpoint"]
    assert "OperationalStateViewpoint" in _aspect_exempt_viewpoints(path)
    assert "SystemStateViewpoint" not in _aspect_exempt_viewpoints(path)
    assert EXPECTED_ASPECTS["SystemStateViewpoint"] not in _allowed_aspects_for_file(path)


def _viewpoint_usages(text: str) -> list[str]:
    code = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"', " ", text, flags=re.S)
    return [
        match.group(1) + "Viewpoint"
        for match in re.finditer(
            r"\bviewpoint\s+(?:<'[^']+'>\s+)?\w+\s*:\s*(?:[\w:]+::)?([A-Za-z0-9_]+)Viewpoint\b",
            code,
        )
    ]


def test_viewpoint_usage_scanner_handles_comments_and_qualified_names() -> None:
    sample = """
    /* viewpoint ignored : SystemStateViewpoint */
    // viewpoint alsoIgnored : SystemStateViewpoint
    viewpoint vp1 : SAF_Viewpoints::SystemStateViewpoint {}
    viewpoint <'VP-2'> vp2 : OperationalStateViewpoint {}
    """
    assert _viewpoint_usages(sample) == ["SystemStateViewpoint", "OperationalStateViewpoint"]


def test_viewpoint_usages_match_file_domain_aspect() -> None:
    de4sdv_viewpoints = set(
        re.findall(r"\bviewpoint\s+def\s+(\w+Viewpoint)\b", DE4SDV_VIEWPOINTS_FILE.read_text(encoding="utf-8"))
    )
    files = (
        sorted(ODD_DIR.glob("*.sysml"))
        + sorted(ARCH_DIR.glob("*.sysml"))
        + sorted(SHARED_ASSETS_DIR.rglob("*.sysml"))
    )
    exercised_operational_state = False
    for path in files:
        allowed = _allowed_aspects_for_file(path)
        if not allowed:
            continue

        source = path.read_text(encoding="utf-8")
        usages = _viewpoint_usages(source)
        exempt = _aspect_exempt_viewpoints(path)
        if path == SHARED_ASSETS_DIR / "adas-ad" / "closed_loop_driving_physical_software_realization.sysml":
            # Only the existing bench boundary view frames the physical context in this realization.
            view = parse_view_spec(source, "closedLoopDrivingPhysicalContextExchangeView")
            assert view is not None and view.viewpoint_type == "PhysicalContextExchangeViewpoint"
            assert usages.count(view.viewpoint_type) == 1
            exempt.add(view.viewpoint_type)
        for viewpoint_name in usages:
            if viewpoint_name in de4sdv_viewpoints:
                continue
            assert viewpoint_name in EXPECTED_ASPECTS, f"Unknown viewpoint {viewpoint_name} in {path.name}"
            if viewpoint_name in exempt:
                if viewpoint_name == "OperationalStateViewpoint":
                    exercised_operational_state = True
                continue
            aspect = EXPECTED_ASPECTS[viewpoint_name]
            assert (
                aspect in allowed
            ), f"{path.name} uses {viewpoint_name} classified as {aspect}, expected one of {sorted(allowed)}"
    assert exercised_operational_state, "Expected OperationalStateViewpoint exemption to be exercised on a real model file"

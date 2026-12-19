import csv
from pathlib import Path

from scripts.render_grid_csv import GRID_METADATA, _wrap, render_csv, render_directory


EXPECTED_MAPPING_AXES = {
    "matrix-aebsSystemFunctionMappingView": (
        "system functions (action usages)",
        "conceptual system elements (part usages)",
    ),
    "matrix-aebsPhysicalLogicalMappingView": (
        "conceptual system elements (part usages)",
        "physical/software elements (part usages)",
    ),
    "matrix-aebsSimulationPhysicalLogicalMappingView": (
        "conceptual system elements (part usages)",
        "simulation/deployment elements (part usages)",
    ),
    "matrix-aebsSimulationPhysicalLogicalItemMappingView": (
        "conceptual exchange items",
        "simulation/deployment exchange items",
    ),
    "matrix-platformSoftwareRequirementFunctionMatrixView": (
        "requirements (requirement usages)",
        "system functions (action usages)",
    ),
    "matrix-platformSoftwareFunctionMappingView": (
        "system functions (action usages)",
        "logical components (part usages)",
    ),
    "matrix-platformAAOSSDVLogicalMappingView": (
        "logical components (part usages)",
        "AAOS SDV software elements (part usages)",
    ),
    "matrix-platformSCORELogicalMappingView": (
        "logical components (part usages)",
        "S-CORE software elements (part usages)",
    ),
}


def test_all_saf_mapping_grids_define_human_readable_axes() -> None:
    assert set(EXPECTED_MAPPING_AXES) <= set(GRID_METADATA)
    for stem, (rows, columns) in EXPECTED_MAPPING_AXES.items():
        metadata = GRID_METADATA[stem]
        assert metadata.row_label == rows
        assert metadata.column_label == columns


def test_aebs_table_titles_distinguish_vehicle_and_engineering_obligations() -> None:
    for owner, subject in (("aebs", "product"), ("aebsAssurance", "assurance")):
        for suffix, topic in (("StakeholderNeedsView", "stakeholder needs"), ("RequirementsView", "draft requirements")):
            stem = f"table-{owner}{suffix}"
            assert stem in GRID_METADATA
            assert GRID_METADATA[stem].title == f"AEBS {subject} {topic}"


def test_middleware_tables_have_human_titles() -> None:
    assert GRID_METADATA["table-platformSoftwareNeedsView"].title == (
        "Platform software stakeholder needs"
    )
    assert GRID_METADATA["table-platformSoftwareRequirementsView"].title == (
        "Platform software system requirements"
    )
    assert GRID_METADATA["table-platformSoftwareVerificationCasesView"].title == (
        "Platform software verification cases"
    )


def test_matrix_svg_labels_row_and_column_element_kinds(tmp_path: Path) -> None:
    source = tmp_path / "matrix-platformSoftwareFunctionMappingView.csv"
    output = tmp_path / "matrix.svg"
    source.write_text(
        ",signalTranslator\ntranslateSignal,↗\n",
        encoding="utf-8",
    )

    render_csv(source, output)

    svg = output.read_text(encoding="utf-8")
    assert "Rows ↓: system functions (action usages)" in svg
    assert "Columns →: logical components (part usages)" in svg
    assert "Maps platform base-service functions to technology-neutral logical components." in svg


def test_render_csv_preserves_grid_headers_cells_and_unicode(tmp_path: Path) -> None:
    source = tmp_path / "aebsSystemFunctionMappingView.csv"
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerows(
            [
                ["Function / Element", "risk & evaluation", "brake coordination"],
                ["assessRisk", "↗", ""],
                ["requestBraking", "", "↗"],
            ]
        )

    output = tmp_path / "diagram-aebsSystemFunctionMappingView.svg"
    render_csv(source, output)

    svg = output.read_text(encoding="utf-8")
    assert "aebsSystemFunctionMappingView" in svg
    assert "risk &amp; evaluation" in svg
    assert "assessRisk" in svg
    assert "requestBraking" in svg
    assert svg.count("↗") == 2
    assert 'role="img"' in svg
    assert "Generated from SysIDE grid CSV" in svg


def test_render_directory_uses_diagram_prefix(tmp_path: Path) -> None:
    source_dir = tmp_path / "csv"
    output_dir = tmp_path / "svg"
    source_dir.mkdir()
    (source_dir / "requirements.csv").write_text(
        "ID,Requirement\nREQ-1,The system shall respond.\n", encoding="utf-8"
    )

    outputs = render_directory(source_dir, output_dir)

    assert outputs == [output_dir / "diagram-requirements.svg"]
    assert outputs[0].is_file()


def test_wrap_splits_long_camelcase_identifiers_inside_column_width() -> None:
    identifier = "eeTimedCarryCommandWithin20MsUnderShapedLoadVerification"
    lines = _wrap(identifier, 360)

    assert len(lines) == 2
    assert "".join(lines) == identifier
    assert all(len(line) <= 42 for line in lines)
    assert lines == [
        "eeTimedCarryCommandWithin20MsUnderShaped",
        "LoadVerification",
    ]


def test_wrap_keeps_short_tokens_and_prose_unchanged() -> None:
    assert _wrap("VC-EE-016", 110) == ["VC-EE-016"]
    assert _wrap("Not started. Scenarios: SC-EE-008.", 360) == [
        "Not started. Scenarios: SC-EE-008."
    ]


def test_render_csv_wraps_long_verification_case_names_without_overflow(tmp_path: Path) -> None:
    source = tmp_path / "table-sampleVerificationCasesView.csv"
    source.write_text(
        "ID,Case,Status\n"
        "VC-EE-016,eeTimedCarryCommandWithin20MsUnderShapedLoadVerification,Not started\n",
        encoding="utf-8",
    )
    output = tmp_path / "diagram-table-sampleVerificationCasesView.svg"

    render_csv(source, output)

    svg = output.read_text(encoding="utf-8")
    assert ">eeTimedCarryCommandWithin20MsUnderShaped</tspan>" in svg
    assert ">LoadVerification</tspan>" in svg


def test_wrap_prefixed_oversized_hyphenated_token_injects_no_internal_space() -> None:
    value = "SC-EE-008: ee-timed-carry-command-within-20ms-underShapedLoad"
    lines = _wrap(value, 360)

    assert all(len(line) <= 42 for line in lines)
    assert lines == [
        "SC-EE-008:",
        "ee-timed-carry-command-within-20ms-under",
        "ShapedLoad",
    ]
    assert "".join(lines[1:]) == "ee-timed-carry-command-within-20ms-underShapedLoad"

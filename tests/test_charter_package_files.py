"""The helper that gives an increment's tests their files, on synthetic folders.

An increment's packages are the ones its charter names in ``expectedArtifacts``. The helper has to refuse what it
cannot resolve to exactly one file: a test that reads fewer files than the increment has passes on less.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from sysml_shapes import charter_package_files

CHARTER = """package Framing {{
  item theCharter : IncrementCharter {{
    attribute :>> expectedArtifacts = {artifacts};
  }}
}}
"""


def _folder(tmp_path: Path, artifacts: str, **files: str) -> Path:
    charter_file = tmp_path / "framing.sysml"
    charter_file.write_text(CHARTER.format(artifacts=artifacts), encoding="utf-8")
    for name, text in files.items():
        (tmp_path / f"{name}.sysml").write_text(text, encoding="utf-8")
    return charter_file


def test_the_files_of_the_named_packages_come_back_sorted(tmp_path: Path):
    charter_file = _folder(tmp_path, '("Needs", "Framing")', needs="package Needs {\n}\n",
                           other="package OtherIncrement {\n}\n")
    assert [path.name for path in charter_package_files(charter_file, "theCharter")] == [
        "framing.sysml", "needs.sysml"], "the file of a package that the charter does not name is left out"


def test_a_package_inside_another_package_is_not_one_that_a_charter_can_name(tmp_path: Path):
    charter_file = _folder(tmp_path, '("Framing", "Inner")', outer="package Outer {\n  package Inner {\n  }\n}\n")
    with pytest.raises(AssertionError, match=r"without exactly one file in its folder: \['Inner'\]"):
        charter_package_files(charter_file, "theCharter")


@pytest.mark.parametrize("value", ["Outer::Inner", "Q-R", ""])
def test_a_value_that_is_not_a_plain_package_name_is_refused_and_not_skipped(tmp_path: Path, value: str):
    charter_file = _folder(tmp_path, f'("Framing", "{value}")')
    with pytest.raises(AssertionError, match="not plain package names"):
        charter_package_files(charter_file, "theCharter")


@pytest.mark.parametrize("value", ["Nee//*x*/ds", "Route//*x*/VerificationEvidence"])
def test_note_markers_in_a_package_name_cannot_create_a_match(tmp_path: Path, value: str):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    (shared / "cases.sysml").write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    charter = _folder(domain, f'("Framing", "{value}")', needs="package Needs {}")
    with pytest.raises(AssertionError, match="not plain package names") as error:
        charter_package_files(charter, "theCharter")
    assert value in str(error.value)


def test_charter_reads_the_real_list_and_ignores_notes_between_its_values(tmp_path: Path):
    charter = _folder(tmp_path, '("Framing", //* "Other" */ "Needs")', needs="package Needs {}")
    text = charter.read_text(encoding="utf-8").replace(
        "attribute :>>", 'attribute note = "https://example.org/}"; attribute :>>')
    charter.write_text(text, encoding="utf-8")
    assert charter_package_files(charter, "theCharter") == (charter, tmp_path / "needs.sysml")


@pytest.mark.parametrize("gap", ["//* end */", "/* end */", "// end\n", " \n"],
                         ids=["note", "block", "line", "whitespace"])
@pytest.mark.parametrize("following", ["", '; attribute label = ("RouteVerificationEvidence")'],
                         ids=["last", "before-label"])
def test_charter_list_ends_at_its_own_semicolon(tmp_path: Path, gap: str, following: str):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    (shared / "cases.sysml").write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    charter = _folder(domain, '("Framing")' + gap + following)
    assert charter_package_files(charter, "theCharter") == (charter,)


def test_unclosed_charter_list_cannot_borrow_a_later_closing_parenthesis(tmp_path: Path):
    charter = _folder(tmp_path, '("Framing"; attribute label = ("Other")', other="package Other {}")
    with pytest.raises(AssertionError, match="lists no expectedArtifacts"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("extra", ['"Missing"', '//* note */ "Missing"', "'Missing'", '"//* note */"'])
def test_charter_cannot_hide_a_literal_after_the_list(tmp_path: Path, extra: str):
    charter = _folder(tmp_path, f'("Framing") {extra}')
    with pytest.raises(AssertionError, match="expectedArtifacts"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("earlier", [
    "attribute artifactCopy = expectedArtifacts;",
    'attribute isDecoy = expectedArtifacts == ("Decoy");',
], ids=["reference", "comparison"])
def test_an_earlier_reference_is_not_the_artifact_assignment(tmp_path: Path, earlier: str):
    charter = _folder(tmp_path, '("Framing")', decoy="package Decoy {}")
    text = charter.read_text(encoding="utf-8").replace(
        "attribute :>> expectedArtifacts",
        f"{earlier}\n    attribute :>> expectedArtifacts",
    )
    charter.write_text(text, encoding="utf-8")
    assert charter_package_files(charter, "theCharter") == (charter,)


def test_quoted_text_in_a_trailing_note_is_not_a_literal(tmp_path: Path):
    charter = _folder(tmp_path, '("Framing") //* "Missing"; */ // another note\n')
    assert charter_package_files(charter, "theCharter") == (charter,)


def test_a_package_in_two_files_is_refused(tmp_path: Path):
    charter_file = _folder(tmp_path, '("Framing", "Needs")', needs="package Needs {\n}\n",
                           needs_again="package Needs {\n}\n")
    with pytest.raises(AssertionError, match=r"without exactly one file in its folder: \['Needs'\]"):
        charter_package_files(charter_file, "theCharter")


def test_a_package_of_another_folder_is_refused(tmp_path: Path):
    charter_file = _folder(tmp_path, '("Framing", "Elsewhere")')
    other = tmp_path / "other"
    other.mkdir()
    (other / "elsewhere.sysml").write_text("package Elsewhere {\n}\n", encoding="utf-8")
    with pytest.raises(AssertionError, match=r"without exactly one file in its folder: \['Elsewhere'\]"):
        charter_package_files(charter_file, "theCharter")


def test_relative_charter_keeps_the_shared_verification_folder(tmp_path: Path, monkeypatch):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    charter = _folder(domain, '("Framing", "RouteVerificationEvidence")')
    cases = shared / "cases.sysml"
    cases.write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    monkeypatch.chdir(domain.parent)
    paths = charter_package_files(charter.relative_to(domain.parent), "theCharter")
    assert {path.resolve() for path in paths} == {charter.resolve(), cases.resolve()}


def test_transitional_charter_finds_only_its_named_verification_package(tmp_path: Path):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    charter = _folder(domain, '("Framing", "RouteVerificationEvidence")')
    cases = shared / "cases.sysml"
    cases.write_text("//*\npackage RouteVerificationEvidence {}\n*/\npackage Other {}", encoding="utf-8")
    with pytest.raises(AssertionError, match=r"in the permitted folders: \['RouteVerificationEvidence'\]"):
        charter_package_files(charter, "theCharter")
    cases.write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    (shared / "other.sysml").write_text("package OtherVerificationEvidence {}", encoding="utf-8")
    assert charter_package_files(charter, "theCharter") == (charter, cases)
    (domain / "copy.sysml").write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    with pytest.raises(AssertionError, match="RouteVerificationEvidence"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("decoy", [
    'package Other { attribute url : ScalarValues::String = "https://example.org"; //*\n'
    'package RouteVerificationEvidence {}\n*/\n}',
    'package Other {\npackage RouteVerificationEvidence {}\n}',
    'package Other { attribute example : ScalarValues::String = "}\npackage RouteVerificationEvidence {}\n"; }',
], ids=["url-before-note", "unindented-nested", "quoted"])
def test_shared_verification_must_be_a_top_level_declaration(tmp_path: Path, decoy: str):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    charter = _folder(domain, '("Framing", "RouteVerificationEvidence")')
    cases = shared / "cases.sysml"
    cases.write_text(decoy, encoding="utf-8")
    with pytest.raises(AssertionError, match=r"in the permitted folders: \['RouteVerificationEvidence'\]"):
        charter_package_files(charter, "theCharter")


def test_verification_folder_cannot_supply_a_missing_product_package(tmp_path: Path):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    shared = tmp_path / "shared-assets/verification"
    shared.mkdir(parents=True)
    charter = _folder(domain, '("Framing", "RouteVerificationEvidence", "RouteNeedsRequirements")')
    (shared / "cases.sysml").write_text("package RouteVerificationEvidence {}", encoding="utf-8")
    (shared / "wrong.sysml").write_text("package RouteNeedsRequirements {}", encoding="utf-8")
    with pytest.raises(AssertionError, match=r"in the permitted folders: \['RouteNeedsRequirements'\]"):
        charter_package_files(charter, "theCharter")


def test_a_package_that_only_a_comment_declares_is_refused(tmp_path: Path):
    charter_file = _folder(tmp_path, '("Framing", "Needs")', needs="/*\npackage Needs {\n}\n*/\npackage Later {\n}\n")
    with pytest.raises(AssertionError, match=r"without exactly one file in its folder: \['Needs'\]"):
        charter_package_files(charter_file, "theCharter")


def test_a_charter_without_a_list_of_packages_is_refused(tmp_path: Path):
    charter_file = _folder(tmp_path, '"Framing"')
    with pytest.raises(AssertionError, match="lists no expectedArtifacts"):
        charter_package_files(charter_file, "theCharter")


@pytest.mark.parametrize("stem, other", [("DriverAssistance", "ClosedLoopDriving"),
                                         ("ClosedLoopDriving", "DriverAssistance")])
@pytest.mark.parametrize("layer", ["OperationalContext", "CapabilityClassification", "NeedsRequirements",
                                   "FunctionalArchitecture", "LogicalArchitecture", "PhysicalSoftwareRealization"])
def test_driving_charter_finds_only_the_named_adas_layer(tmp_path: Path, monkeypatch, stem, other, layer):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    adas = tmp_path / "shared-assets/adas-ad"
    adas.mkdir(parents=True)
    name = f"DE4SDV_{stem}{layer}"
    charter = _folder(domain, f'("Framing", "{name}")')
    provider = adas / "layer.sysml"
    (adas / "other.sysml").write_text(f"package DE4SDV_{other}{layer} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"without exactly one file .*: \['{name}'\]"):
        charter_package_files(charter, "theCharter")
    provider.write_text(f"package {name} {{}}", encoding="utf-8")
    monkeypatch.chdir(domain.parent)
    assert charter_package_files(Path("driving/framing.sysml"), "theCharter") == (charter, provider)
    (domain / "copy.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"in the permitted folders: \['{name}'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("misplaced", [
    "DE4SDV_DriverAssistanceVariabilityConfiguration", "DE4SDV_DriverAssistanceVerificationEvidence",
    "DE4SDV_DriverAssistanceNeedsRequirementsExtra",
    "DE4SDV_DriverAssistancePhysicalSoftwareRealizationExtra", "OtherLogicalArchitecture", "OtherOperationalContext",
    "DE4SDV_OtherCapabilityClassification", "DE4SDV_ClosedLoopDrivingCapabilityClassificationExtra",
    "DE4SDV_OtherPhysicalSoftwareRealization", "DE4SDV_ClosedLoopDrivingVariabilityConfiguration",
    "DE4SDV_OtherNeedsRequirements", "DE4SDV_ClosedLoopDrivingNeedsRequirementsExtra",
])
def test_a_valid_adas_layer_does_not_admit_other_packages(tmp_path: Path, misplaced: str):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    adas = tmp_path / "shared-assets/adas-ad"
    adas.mkdir(parents=True)
    name = "DE4SDV_ClosedLoopDrivingFunctionalArchitecture"
    charter = _folder(domain, f'("Framing", "{name}", "{misplaced}")')
    (adas / "valid.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    (adas / "wrong.sysml").write_text(f"package {misplaced} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"in the permitted folders: \['{misplaced}'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("layer", ["LogicalArchitecture", "CapabilityClassification", "NeedsRequirements",
                                   "PhysicalSoftwareRealization"])
def test_other_domains_cannot_resolve_driving_layers_in_adas(tmp_path: Path, layer: str):
    domain = tmp_path / "features/hmi"
    domain.mkdir(parents=True)
    adas = tmp_path / "shared-assets/adas-ad"
    adas.mkdir(parents=True)
    name = f"DE4SDV_DriverAssistance{layer}"
    charter = _folder(domain, f'("Framing", "{name}")')
    (adas / "layer.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"in the permitted folders: \['{name}'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("short", ["<'HMI-CTX'>", "<ctx>"])
def test_short_name_does_not_hide_a_chartered_package(tmp_path, short):
    local = tmp_path / "features/hmi"
    design = tmp_path / "shared-assets/hmi"
    verification = tmp_path / "shared-assets/verification"
    for folder in (local, design, verification):
        folder.mkdir(parents=True)
    name = "DE4SDV_HmiDisplayOperationalContext"
    charter = _folder(local, f'("Framing", "{name}")')
    provider = design / "context.sysml"
    ordinary = f"package {name} {{}}"
    tagged = f"package {short} {name} {{}}"
    provider.write_text(ordinary, encoding="utf-8")
    for folder in (local, design, verification):
        copy = folder / "extra.sysml"
        copy.write_text(f"/* {tagged} */ package Nested {{ {tagged} }}", encoding="utf-8")
        assert charter_package_files(charter, "theCharter") == (charter, provider)
        copy.write_text(tagged, encoding="utf-8")
        with pytest.raises(AssertionError, match=rf"in the permitted folders: \['{name}'\]"):
            charter_package_files(charter, "theCharter")
        copy.unlink()
    provider.write_text(tagged, encoding="utf-8")
    assert charter_package_files(charter, "theCharter") == (charter, provider)


@pytest.mark.parametrize("shared", ["hmi", "verification"])
def test_local_hmi_framing_has_no_second_owner(tmp_path: Path, shared: str) -> None:
    local = tmp_path / "features/hmi"
    other = tmp_path / "shared-assets" / shared
    local.mkdir(parents=True)
    other.mkdir(parents=True)
    charter = _folder(local, '("Framing")')
    assert charter_package_files(charter, "theCharter") == (charter,)
    (other / "duplicate.sysml").write_text("package Framing {}", encoding="utf-8")
    with pytest.raises(AssertionError, match=r"in the permitted folders: \['Framing'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("shared", ["adas-ad", "verification"])
def test_local_odd_framing_has_no_second_owner(tmp_path: Path, shared: str) -> None:
    local = tmp_path / "features/odd"
    other = tmp_path / "shared-assets" / shared
    local.mkdir(parents=True)
    other.mkdir(parents=True)
    charter = _folder(local, '("Framing")')
    assert charter_package_files(charter, "theCharter") == (charter,)
    (other / "duplicate.sysml").write_text("package Framing {}", encoding="utf-8")
    with pytest.raises(AssertionError, match=r"in the permitted folders: \['Framing'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("layer, owner", [
    ("OperationalContext", "shared-assets/adas-ad"),
    ("CapabilityClassification", "shared-assets/adas-ad"),
    ("NeedsRequirements", "shared-assets/adas-ad"),
    ("FunctionalArchitecture", "shared-assets/adas-ad"),
    ("LogicalArchitecture", "shared-assets/adas-ad"),
    ("PhysicalSoftwareRealization", "shared-assets/adas-ad"),
    ("VerificationEvidence", "shared-assets/verification"),
])
def test_odd_charter_requires_exactly_one_provider_in_its_owner(tmp_path, monkeypatch, layer, owner):
    domain = tmp_path / "features/odd"
    domain.mkdir(parents=True)
    name = f"DE4SDV_ODDMonitoring{layer}"
    charter = _folder(domain, f'("Framing", "{name}")')
    monkeypatch.chdir(domain.parent)
    source = f"package {name} {{}}"
    error = rf"without exactly one file .*: \['{name}'\]"
    provider = tmp_path / owner / "layer.sysml"
    provider.parent.mkdir(parents=True)
    provider.write_text(f"//* {source} */\npackage Other {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=error):
        charter_package_files(charter, "theCharter")
    provider.write_text(source, encoding="utf-8")
    assert charter_package_files(Path("odd/framing.sysml"), "theCharter") == (charter, provider)
    for folder in (domain, tmp_path / "shared-assets/adas-ad", tmp_path / "shared-assets/verification"):
        folder.mkdir(parents=True, exist_ok=True)
        duplicate = folder / "duplicate.sysml"
        duplicate.write_text(source, encoding="utf-8")
        with pytest.raises(AssertionError, match=error):
            charter_package_files(charter, "theCharter")
        duplicate.write_text("package Unrelated {}", encoding="utf-8")


@pytest.mark.parametrize("misplaced, folder", [
    ("DE4SDV_ODDMonitoringLogicalArchitecture", "features/odd"),
    ("DE4SDV_ODDMonitoringVerificationEvidence", "shared-assets/adas-ad"),
    ("DE4SDV_ODDMonitoringVariabilityConfiguration", "shared-assets/adas-ad"),
    ("DE4SDV_ODDMonitoringFraming", "shared-assets/verification"),
    ("DE4SDV_ClosedLoopDrivingNeedsRequirements", "shared-assets/adas-ad"),
    ("OtherVerificationEvidence", "shared-assets/verification"),
])
def test_odd_context_does_not_admit_misplaced_packages(tmp_path, misplaced, folder):
    domain = tmp_path / "features/odd"
    domain.mkdir(parents=True)
    name = "DE4SDV_ODDMonitoringOperationalContext"
    charter = _folder(domain, f'("Framing", "{name}", "{misplaced}")')
    adas = tmp_path / "shared-assets/adas-ad"
    adas.mkdir(parents=True)
    (adas / "valid.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    wrong = tmp_path / folder / "wrong.sysml"
    wrong.parent.mkdir(parents=True, exist_ok=True)
    wrong.write_text(f"package {misplaced} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"in the permitted folders: \['{misplaced}'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("layer, folder", [("OperationalContext", "adas-ad"), ("VerificationEvidence", "verification")])
def test_driving_charter_cannot_claim_shared_odd_packages(tmp_path, layer, folder):
    domain = tmp_path / "features/driving"
    domain.mkdir(parents=True)
    name = f"DE4SDV_ODDMonitoring{layer}"
    charter = _folder(domain, f'("Framing", "{name}")')
    shared = tmp_path / "shared-assets" / folder
    shared.mkdir(parents=True)
    (shared / "layer.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"without exactly one file .*: \['{name}'\]"):
        charter_package_files(charter, "theCharter")


@pytest.mark.parametrize("layer", [
    "OperationalContext", "CapabilityClassification", "NeedsRequirements", "FunctionalArchitecture",
    "LogicalArchitecture", "PhysicalSoftwareRealization", "VerificationEvidence",
])
def test_hmi_charter_requires_the_unique_layer_in_its_own_folder(tmp_path, monkeypatch, layer):
    local = tmp_path / "features/hmi"
    design = tmp_path / "shared-assets/hmi"
    verification = tmp_path / "shared-assets/verification"
    for folder in (local, design, verification):
        folder.mkdir(parents=True)
    name = f"DE4SDV_HmiDisplay{layer}"
    charter = _folder(local, f'("Framing", "{name}")')
    monkeypatch.chdir(local.parent)
    relative = Path("hmi/framing.sysml")
    provider = (verification if layer == "VerificationEvidence" else design) / "layer.sysml"
    source = f"package {name} {{}}"
    error = rf"without exactly one file .*: \['{name}'\]"
    provider.write_text(f"/* {source} */", encoding="utf-8")
    with pytest.raises(AssertionError, match=error):
        charter_package_files(relative, "theCharter")
    provider.write_text(source, encoding="utf-8")
    assert charter_package_files(relative, "theCharter") == (charter, provider)
    for folder in (local, design, verification):
        copy = folder / "duplicate.sysml"
        copy.write_text(source, encoding="utf-8")
        with pytest.raises(AssertionError, match=error):
            charter_package_files(relative, "theCharter")
        copy.unlink()
    provider.unlink()
    for folder in (local, design, verification):
        if folder != provider.parent:
            wrong = folder / "misplaced.sysml"
            wrong.write_text(source, encoding="utf-8")
            with pytest.raises(AssertionError, match=error):
                charter_package_files(relative, "theCharter")
            wrong.unlink()


@pytest.mark.parametrize("domain, name, owner", [
    ("driving", "DE4SDV_HmiDisplayVerificationEvidence", "verification"),
    ("driving", "DE4SDV_HmiDisplayOperationalContext", "hmi"),
    ("hmi", "DE4SDV_HmiDisplayVariabilityConfiguration", "hmi"),
    ("hmi", "DE4SDV_HmiDisplayFraming", "hmi"),
    ("hmi", "OtherVerificationEvidence", "verification"),
])
def test_shared_hmi_lookup_does_not_admit_other_packages(tmp_path, domain, name, owner):
    local = tmp_path / "features" / domain
    shared = tmp_path / "shared-assets" / owner
    local.mkdir(parents=True)
    shared.mkdir(parents=True)
    charter = _folder(local, f'("Framing", "{name}")')
    (shared / "other.sysml").write_text(f"package {name} {{}}", encoding="utf-8")
    with pytest.raises(AssertionError, match=rf"without exactly one file .*: \['{name}'\]"):
        charter_package_files(charter, "theCharter")

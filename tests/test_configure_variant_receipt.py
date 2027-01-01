"""The configurator, the product-model projection writer of the PLEML receipts (ADR 0022).

The writer of ``tools/configure_variant.py`` generates the projection of one
configuration of a committed PLEML receipt after replaying it offline. Each
committed projection regenerates from its receipt byte for byte.
The ordering and labelling rules of the receipt content are unit-tested on a
synthetic record, and the provenance helpers of the writer on synthetic
files.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from projection_sources import committed_projections, without_requirement_inventory
from sysml_shapes import code_with_offsets

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/configure_variant.py"
PLE = ROOT / "model-based-product-line-engineering"
RECEIPTS = PLE / "feature-models/receipts"
_SPEC = importlib.util.spec_from_file_location("_configure_variant_receipt_mode", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
configurator = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(configurator)


PROJECTIONS = committed_projections()


def _receipt_of(document: str) -> Path:
    [path] = [path for path in sorted(RECEIPTS.glob("*.receipt.json"))
              if document in json.loads(path.read_text(encoding="utf-8"))["model_sources"]]
    return path


def _assert_provenance(text: str, receipt: Path, document: str) -> None:
    """Check the header against the files, not another format from the same writer."""
    elements = json.loads(receipt.read_text(encoding="utf-8"))["elements"]
    header = text.partition("*/")[0].splitlines()
    for label, path in (("Receipt", receipt), ("Elements", receipt.parent / elements["path"]),
                        ("Feature configuration", ROOT / document)):
        prefix = f" * {label} SHA-256: "
        assert [line for line in header if line.startswith(prefix)] == [
            prefix + hashlib.sha256(path.read_bytes()).hexdigest()
        ], f"{label} SHA-256 for {document}"


def _run(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True, cwd=ROOT,
                          check=False, timeout=120)


def test_nine_committed_projections_name_their_configuration() -> None:
    from scripts import run_ple_authority as runner

    assert sorted(PROJECTIONS) == sorted(runner.CONFIGURATIONS)


@pytest.mark.parametrize("document", sorted(PROJECTIONS), ids=lambda document: Path(document).stem)
def test_each_committed_projection_regenerates_from_its_receipt(document: str, tmp_path: Path) -> None:
    receipt = _receipt_of(document)
    output = tmp_path / "projection.sysml"
    result = _run("--receipt", str(receipt), "--configuration", document, "--format", "pleml", "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert output.read_bytes() == PROJECTIONS[document].read_bytes()
    text = output.read_text(encoding="utf-8")
    assert f" * Receipt: {receipt.relative_to(ROOT).as_posix()}\n" in text
    assert f" * Feature configuration: {document} (" in text
    assert "product model from PLEML configuration receipt." in text
    _assert_provenance(text, receipt, document)


@pytest.mark.parametrize("document", sorted(PROJECTIONS), ids=lambda document: Path(document).stem)
def test_automatic_and_legacy_formats_on_the_served_models(document: str, tmp_path: Path) -> None:
    """A flat projection remains available only where it can carry the decisions."""
    receipt = _receipt_of(document)
    models = json.loads(receipt.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    [(model, record)] = [(m, c) for m in models for c in m["configurations"] if c["source"] == document]
    args = ("--receipt", str(receipt), "--configuration", document)
    default, legacy = tmp_path / "default.sysml", tmp_path / "legacy.sysml"
    auto = _run(*args, "--output", str(default))
    assert auto.returncode == 0, auto.stderr
    explicit = tmp_path / "auto.sysml"
    result = _run(*args, "--format", "auto", "--output", str(explicit))
    assert result.returncode == 0, result.stderr
    assert default.read_bytes() == explicit.read_bytes() == PROJECTIONS[document].read_bytes()
    flat = _run(*args, "--format", "legacy", "--output", str(legacy))
    if model.get("element_bindings") or model.get("derived_variant_bindings"):
        assert flat.returncode == 2 and "use --format pleml" in flat.stderr
        assert not legacy.exists()
        return
    assert flat.returncode == 0, flat.stderr
    assert default.read_bytes() != legacy.read_bytes()
    text = legacy.read_text(encoding="utf-8")
    assert "projection from PLEML configuration receipt." in text
    assert f" * Receipt: {receipt.relative_to(ROOT).as_posix()}\n" in text
    assert f" * Feature configuration: {document} (" in text
    _assert_provenance(text, receipt, document)
    _assert_flat_projection(text, model, record)


def _assert_flat_projection(text: str, model: dict, record: dict) -> None:
    projection = model["projection"]
    owner = projection["owner"]
    code = code_with_offsets(text)
    assert not re.search(r"\bpackage\b", code)
    assert "part def " in code.partition("{")[0]
    assert re.findall(r"(?m)^private import (\w+::\w+);", code) == [f"{projection['package']}::{owner}"]
    assert re.findall(r"(?m)^part def (\w+) :> (\w+) \{", code) == [(record["projection_name"], owner)]
    _assert_selection_labels(text, model, record, prefix="  ")
    _assert_variant_assignments(text, record)


def _unified_inputs() -> dict:
    return dict(
        name="Sample", configuration_name="sample", feature_model_name="SampleFeatures",
        description='A note about part extra; and the text "} /* */".',
        projections=[{"package": "Assets", "owner": "Vehicle", "label": "vehicle"},
                     {"package": "Contracts", "owner": "Needs", "label": "needs"}],
        root_kinds={"Assets::Vehicle": "PartDefinition", "Contracts::Needs": "RequirementDefinition"},
        variant_entries_by_owner={"Assets::Vehicle": [(("drive", "mode"), "action", "slow", ("part",))]},
        optional_entries_by_owner={"Assets::Vehicle": [(("drive",), "part", 1, ()),
                                                       (("screen",), "part", 0, ())],
                                   "Contracts::Needs": [(("visibility",), "requirement", 1, ())]},
        derived_ids_by_variation={}, capability_annotations=[], active_requirements=[],
        active_verification_cases=[], admission={}, provenance=["synthetic"], source="synthetic",
    )


def test_unified_product_lists_keep_each_decision_separate() -> None:
    from scripts.check_prose_clarity import check_text

    inputs = _unified_inputs()
    inputs["active_requirements"] = [{"short_name": f"REQ-{i}"} for i in range(32)]
    inputs["active_verification_cases"] = [{"short_name": f"CASE-{i}"} for i in range(64)]
    inputs["capability_annotations"] = [("options.display", "enabled")]
    text = configurator.render_pleml_product_model(**inputs)
    assert not check_text(text, path="sample.sysml", suffix=".sysml")
    rows = re.findall(r"(?m)^     \* - (.+)$", text)
    assert rows == [
        "visibility = [1]",
        *(f"REQ-{i} (core)" for i in range(32)),
        "drive.mode = slow", "drive = [1]", "screen = [0]",
        *(f"CASE-{i}" for i in range(64)),
        "options.display = enabled",
    ]


def _unified_example() -> str:
    return configurator.render_pleml_product_model(**_unified_inputs())


@pytest.mark.parametrize("kind", [None, "UnknownDefinition"])
def test_unified_writer_never_guesses_a_root_keyword(kind):
    inputs = _unified_inputs()
    key = "Contracts::Needs"
    assert inputs["root_kinds"].pop(key) == "RequirementDefinition"
    if kind is not None:
        inputs["root_kinds"][key] = kind
    with pytest.raises(ValueError, match="projection root Contracts::Needs"):
        configurator.render_pleml_product_model(**inputs)


def test_unified_writer_rejects_repeated_projection_root():
    inputs = _unified_inputs()
    inputs["projections"].append(dict(inputs["projections"][0]))
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures"):
        configurator.render_pleml_product_model(**inputs)


def _two_part_inputs(requirements, owner):
    inputs = _unified_inputs()
    if not requirements:
        inputs["projections"].pop()
        del inputs["root_kinds"]["Contracts::Needs"]
        del inputs["optional_entries_by_owner"]["Contracts::Needs"]
    inputs["projections"].append({"package": "Other", "owner": owner, "label": "secondary"})
    inputs["root_kinds"][f"Other::{owner}"] = "PartDefinition"
    inputs["optional_entries_by_owner"][f"Other::{owner}"] = [(("camera",), "part", 0, ())]
    return inputs


@pytest.mark.parametrize("requirements", [False, True])
def test_adding_sensors_keeps_the_requirement_inventory_with_its_owner(requirements):
    inputs = _two_part_inputs(requirements, "Sensors")
    inputs["active_requirements"] = [{"short_name": "REQ-001"}]
    text = configurator.render_pleml_product_model(**inputs)
    owner = "requirement def SampleRequirements :> Needs" if requirements else "part def Sample :> Vehicle"
    report = "     * Active requirements (1):\n     * - REQ-001 (core)\n"
    assert text.count(report) == 1
    primary_doc = text.split(owner + " {\n    doc /*", 1)[1].split("*/", 1)[0]
    assert report in primary_doc, "secondary sensor root took the requirement inventory"


@pytest.mark.parametrize("form", ["plain", "qualified", "foreign", "wrong", "duplicate"])
def test_requirement_report_belongs_to_the_recorded_primary_root(form):
    """The writer qualifies the superclass if another root has the same name."""
    receipt = json.loads((RECEIPTS / "sdv_product_line.receipt.json").read_text(encoding="utf-8"))
    [model] = receipt["evaluation"]["feature_models"]
    primary = model["projection"]
    owner = primary["owner"]
    checked = []
    for record in model["configurations"]:
        if record["source"] not in PROJECTIONS or not record["active_requirements"]:
            continue
        path = PROJECTIONS[record["source"]]
        text = path.read_text(encoding="utf-8")
        part = f"part def {record['projection_name']} :> "
        [header] = re.finditer(rf"\b{re.escape(part)}([\w:]+) \{{", code_with_offsets(text))
        assert header[1] in {owner, f"{primary['package']}::{owner}"}, path
        if form == "duplicate":
            text += f"\n{part}Other::{owner} {{ doc /* unrelated */ }}\n"
        else:
            superclass = {"plain": owner, "qualified": f"{primary['package']}::{owner}",
                          "wrong": "Different", "foreign": f"Other::{owner}"}[form]
            text = text[:header.start(1)] + superclass + text[header.end(1):]
        if form in {"plain", "qualified"}:
            assert "Active requirements (" not in without_requirement_inventory(path, text)
        else:
            with pytest.raises(AssertionError, match="requirement inventory owner"):
                without_requirement_inventory(path, text)
        checked.append(path)
    assert checked


@pytest.mark.parametrize("requirements", [False, True])
@pytest.mark.parametrize("shared_name", [False, True])
def test_another_root_preserves_the_part_imported_by_member_products(requirements, shared_name):
    inputs = _two_part_inputs(requirements, "Vehicle" if shared_name else "Sensors")
    code = code_with_offsets(configurator.render_pleml_product_model(**inputs))
    assert re.findall(r"\bpackage (\w+) \{", code) == ["DE4SDV_SampleProductModel"]
    primary = "Assets::Vehicle" if shared_name else "Vehicle"
    secondary = ("Sample_Other_Vehicle", "Other::Vehicle") if shared_name else ("Sample_Sensors", "Sensors")
    assert re.findall(r"\bpart def (\w+) :> ([\w:]+) \{", code) == [("Sample", primary), secondary]
    assert code.count("requirement def SampleRequirements :> Needs {") == int(requirements)
    first, second = code.split(f"part def {secondary[0]} :>")
    assert "part :>> screen[0];" in first and "part :>> camera[0];" not in first
    assert "part :>> camera[0];" in second and "part :>> screen[0];" not in second


@pytest.mark.parametrize("collision", ["Vehicle", "Sensors", "Needs", "SampleRequirements"])
def test_local_definition_cannot_hide_a_projection_root(collision):
    requirements = collision in ("Needs", "SampleRequirements")
    owner = "SampleRequirements" if collision == "SampleRequirements" else "Sensors"
    inputs = _two_part_inputs(requirements, owner)
    name = inputs["name"] = "Sample" if collision == "SampleRequirements" else collision
    code = code_with_offsets(configurator.render_pleml_product_model(**inputs))
    expected = [(name, "Assets::Vehicle" if collision == "Vehicle" else "Vehicle"),
                (f"{name}_{owner}", f"Other::{owner}" if collision == owner else owner)]
    if requirements:
        expected.insert(0, (f"{name}Requirements", "Contracts::Needs" if collision == "Needs" else "Needs"))
    assert re.findall(r"\bdef (\w+) :> ([\w:]+) \{", code) == expected
    imports = re.findall(r"\bprivate import ([\w:]+);", code)
    assert len(imports) == len(set(imports)) == len(expected) + 1
    assert set(imports) == {"PLEML::FCFGB"} | {
        p["package"] if p["owner"] == collision else f"{p['package']}::{p['owner']}"
        for p in inputs["projections"]
    }


def test_direct_imports_do_not_reserve_their_source_packages():
    inputs = _two_part_inputs(False, "Assets")
    inputs["name"] = "Other"
    code = code_with_offsets(configurator.render_pleml_product_model(**inputs))
    assert re.findall(r"\bprivate import ([\w:$]+);", code) == [
        "PLEML::FCFGB", "$::Assets::Vehicle", "$::Other::Assets",
    ]
    assert re.findall(r"\bpart def (\w+) :> ([\w:]+) \{", code) == [
        ("Other", "Vehicle"), ("Other_Assets", "Assets"),
    ]


def test_imports_propagate_only_required_package_names():
    inputs = _two_part_inputs(False, "Assets")
    inputs["name"] = "Vehicle"
    inputs["projections"].append({"package": "More", "owner": "Other", "label": "third"})
    inputs["root_kinds"]["More::Other"] = "PartDefinition"
    code = code_with_offsets(configurator.render_pleml_product_model(**inputs))
    assert re.findall(r"\bprivate import ([\w:$]+);", code) == [
        "PLEML::FCFGB", "Assets", "Other", "More",
    ]
    assert re.findall(r"\bpart def (\w+) :> ([\w:]+) \{", code) == [
        ("Vehicle", "Assets::Vehicle"), ("Vehicle_Assets", "Other::Assets"),
        ("Vehicle_Other", "More::Other"),
    ]


def test_annotation_import_uses_global_scope_when_its_package_is_hidden():
    inputs = _two_part_inputs(False, "PLEML")
    code = code_with_offsets(configurator.render_pleml_product_model(**inputs))
    assert re.findall(r"\bprivate import ([\w:$]+);", code) == [
        "$::PLEML::FCFGB", "Assets::Vehicle", "Other::PLEML",
    ]


@pytest.mark.parametrize("name", ["Assets", "FCFGB"])
def test_writer_refuses_to_hide_a_required_package_or_annotation(name):
    inputs = _two_part_inputs(False, "Vehicle")
    inputs["name"] = name
    with pytest.raises(ValueError, match="projection name collision"):
        configurator.render_pleml_product_model(**inputs)


def test_distinct_roots_cannot_emit_the_same_definition_name():
    inputs = _two_part_inputs(False, "Vehicle")
    inputs["projections"].append({"package": "More", "owner": "Other_Vehicle", "label": "third"})
    inputs["root_kinds"]["More::Other_Vehicle"] = "PartDefinition"
    with pytest.raises(ValueError, match="projection name collision"):
        configurator.render_pleml_product_model(**inputs)


@pytest.mark.parametrize("prefix", [(), ("bay",), ("screen",)])
def test_unified_writer_rejects_extra_members_in_ancestor_keywords(prefix):
    inputs = _unified_inputs()
    kinds = ("part",) * len(prefix) + ("part :>> rack; part extra; part",)
    inputs["variant_entries_by_owner"]["Assets::Vehicle"].append(
        (prefix + ("rack", "mode"), "action", "slow", kinds)
    )
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures.*keyword"):
        configurator.render_pleml_product_model(**inputs)


@pytest.mark.parametrize("child_first", [False, True])
@pytest.mark.parametrize("kinds", [(), ("requirement",), ("part",)])
def test_unified_writer_resolves_selected_parent_before_defaulting(child_first, kinds):
    inputs = _unified_inputs()
    entries = inputs["optional_entries_by_owner"]["Contracts::Needs"]
    entries.append((("visibility", "detail"), "requirement", 1, kinds))
    if child_first:
        entries.reverse()
    if kinds == ("part",):
        with pytest.raises(ValueError, match="OnlyRedefinedFeatures.*type"):
            configurator.render_pleml_product_model(**inputs)
        return
    text = configurator.render_pleml_product_model(**inputs)
    assert "requirement :>> visibility[1] {\n      requirement :>> detail[1];\n    }" in text


@pytest.mark.parametrize("typed_first", [False, True])
def test_unified_writer_uses_supplied_ancestor_kind_across_siblings(typed_first):
    inputs = _unified_inputs()
    entries = [(("group", "left"), "requirement", 1, ()),
               (("group", "right"), "requirement", 1, ("requirement",))]
    if typed_first:
        entries.reverse()
    inputs["optional_entries_by_owner"]["Contracts::Needs"].extend(entries)
    text = configurator.render_pleml_product_model(**inputs)
    assert text.count("requirement :>> group {") == 1
    assert "requirement :>> left[1];" in text and "requirement :>> right[1];" in text


@pytest.mark.parametrize("enabled", [False, True])
def test_unified_writer_preserves_the_performer_on_a_nested_path(monkeypatch, enabled):
    inputs = _unified_inputs()
    entries = inputs["optional_entries_by_owner"]["Assets::Vehicle"]
    entries.extend([(("observe", "sample"), "item", 1, ("perform action",)),
                    (("observe",), "perform action", int(enabled), ())])
    text = configurator.render_pleml_product_model(**inputs)
    if enabled:
        assert "perform action :>> observe[1] {\n      item :>> sample[1];\n    }" in text
    else:
        assert "perform action :>> observe[0];" in text
        assert "item :>> sample" not in text

    original = configurator._render_redefinition_tree

    def drop_perform(*args, **kwargs):
        return [line.replace("perform action :>>", "action :>>") for line in original(*args, **kwargs)]

    monkeypatch.setattr(configurator, "_render_redefinition_tree", drop_perform)
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures: Assets::Vehicle: unexpected redefinition"):
        configurator.render_pleml_product_model(**inputs)


def test_unified_writer_emits_the_members_it_checked(monkeypatch):
    expected = _unified_example()
    assert "action :>> mode = mode::slow;" in expected and "requirement :>> visibility[1];" in expected
    original = configurator._render_redefinition_tree
    monkeypatch.setattr(configurator, "_render_redefinition_tree", lambda *a, **kw: iter(original(*a, **kw)))
    assert _unified_example() == expected


@pytest.mark.parametrize("collection", ["projections", "variant_entries_by_owner", "optional_entries_by_owner"])
@pytest.mark.parametrize("enabled", [0, 1])
def test_unified_writer_keeps_one_shot_inputs(collection, enabled):
    inputs = _unified_inputs()
    inputs["optional_entries_by_owner"]["Assets::Vehicle"] = [(("drive",), "part", enabled, ())]
    expected = configurator.render_pleml_product_model(**inputs)
    assert f"part :>> drive[{enabled}]" in expected
    assert ("action :>> mode = mode::slow;" in expected) == bool(enabled)
    if collection == "projections":
        inputs[collection] = iter(inputs[collection])
    else:
        inputs[collection] = {owner: iter(entries) for owner, entries in inputs[collection].items()}
    assert configurator.render_pleml_product_model(**inputs) == expected


def test_unified_writer_rejects_empty_variant_path_before_formatting():
    inputs = _unified_inputs()
    inputs["variant_entries_by_owner"]["Assets::Vehicle"] = [((), "action", "slow", ())]
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures.*selection path"):
        configurator.render_pleml_product_model(**inputs)


@pytest.mark.parametrize("entry", [
    ((), "part", 1, ()),
    (("drive",), "part", 1, ()),
    (("drive", "mode"), "action", 1, ("part",)),
    (("drive", "mode", "extra"), "part", 1, ("part", "action")),
    (("drive", "other"), "part", 1, ("requirement",)),
    (("screen", "hidden"), "part", 1, ("port",)),
    (("extra",), "part", 2, ()),
])
def test_unified_writer_rejects_ambiguous_or_malformed_selection(entry):
    inputs = _unified_inputs()
    inputs["optional_entries_by_owner"]["Assets::Vehicle"].append(entry)
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures"):
        configurator.render_pleml_product_model(**inputs)


def test_unified_writer_keeps_same_leaf_in_different_paths_and_prunes_disabled_ancestors():
    inputs = _unified_inputs()
    inputs["optional_entries_by_owner"]["Assets::Vehicle"].extend([
        (("drive", "visibility"), "port", 1, ("part",)),
        (("screen", "panel", "visibility"), "port", 1, ("part", "part")),
    ])
    text = configurator.render_pleml_product_model(**inputs)
    assert text.count("requirement :>> visibility[1];") == 1
    assert text.count("port :>> visibility[1];") == 1
    assert "part :>> screen[0];" in text and ":>> panel" not in text


@pytest.mark.parametrize("before, after", [
    ("part :>> drive[1] {", "part drive[1] {"),
    ("action :>> mode = mode::slow;", "action mode = mode::slow;"),
    ("action :>> mode = mode::slow;", "action :>> mode = mode::slow; part extra;"),
    ("action :>> mode = mode::slow;", "action :>> mode = mode::slow;\n      port extra;"),
    ("action :>> mode = mode::slow;", "action :>> mode = mode::fast;"),
    ("part :>> screen[0];", "part :>> screen[0];\n    part :>> extra[1];"),
    ("part :>> screen[0];", "part :>> screen[0];\n    part :>> screen[0];"),
    ("part :>> screen[0];", ""),
    ("requirement :>> visibility[1];", "requirement visibility[1];"),
    ("requirement :>> visibility[1];", "requirement :>> screen[1];"),
    ("part :>> screen[0];", "part :>> screen[0] {\n      part :>> hidden[1];\n    }"),
    ("action :>> mode = mode::slow;", "}\n    action :>> mode = mode::slow;\n    part :>> drive[1] {"),
    ("action :>> mode = mode::slow;\n    }", "action :>> mode = mode::slow;"),
])
def test_unified_writer_refuses_impure_members(monkeypatch, before, after):
    """Corrupt the emitter, not the evaluated selection. Check every root before writing."""
    assert _unified_example().count(before) == 1
    original = configurator._render_redefinition_tree

    def broken(*args, **kwargs):
        lines = original(*args, **kwargs)
        return "\n".join(lines).replace(before, after).splitlines()

    monkeypatch.setattr(configurator, "_render_redefinition_tree", broken)
    with pytest.raises(ValueError, match="OnlyRedefinedFeatures"):
        _unified_example()


@pytest.mark.parametrize("document", sorted(PROJECTIONS), ids=lambda document: Path(document).stem)
def test_unified_format_from_each_committed_configuration(document: str) -> None:
    receipt = _receipt_of(document)
    result = _run("--receipt", str(receipt), "--configuration", document, "--format", "pleml")
    assert result.returncode == 0, result.stderr
    assert f" * Feature configuration: {document} (" in result.stdout

    # Read the decisions directly, not through the writer's receipt adapter.
    models = json.loads(receipt.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    [(model, record)] = [(m, c) for m in models for c in m["configurations"] if c["source"] == document]
    assert result.stdout == PROJECTIONS[document].read_text(encoding="utf-8")
    # Locate the active annotation, then read the literals at the original offsets.
    code = code_with_offsets(result.stdout)
    assert len(re.findall(r"\bprivate\s+import\s+PLEML::FCFGB;", code)) == 1
    annotations = list(re.finditer(r"@FCFGB\s*\{([^{}]*)\}", code))
    assert len(annotations) == 1, "expected one active @FCFGB"
    start, end = annotations[0].span(1)
    assert [line.strip() for line in result.stdout[start:end].strip().splitlines()] == [
        f'featureConfiguration = "{record["configuration"]}";',
        f'featureModel = "{model["feature_model"]}";',
    ], f"@FCFGB identity for {document}"
    admitted = "true" if record["admission"]["admitted"] else "false"
    assert f" * Governed scope admitted: {admitted}.\n" in result.stdout
    _assert_variant_assignments(result.stdout, record)


def _assert_variant_assignments(text: str, record: dict) -> None:
    expected = sorted(f"part :>> {v['variation']} = {v['variation']}::{v['variant']};"
                      for v in record["derived_variants"])
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    assignments = sorted(line.strip() for line in code.splitlines() if ":>>" in line and "=" in line)
    assert expected and assignments == expected


def test_the_configurator_names_a_configuration_three_ways() -> None:
    receipt = RECEIPTS / "sdv_product_line.receipt.json"
    texts = {name: _run("--receipt", str(receipt), "--configuration", name).stdout
             for name in ("aebsAutowareLinuxLidarCamera", "AEBSAutowareLinuxLidarCamera",
                          "model-based-product-line-engineering/feature-configurations/"
                          "aebs_autoware_linux_lidar_camera.sysml")}
    assert len(set(texts.values())) == 1 and "part def AEBSAutowareLinuxLidarCamera :> SDVPlatformStack {" in (
        next(iter(texts.values())))


def test_the_configurator_refuses_an_invalid_configuration() -> None:
    result = _run("--receipt", str(RECEIPTS / "sdv_product_line.receipt.json"), "--configuration",
                  "invalidSCOREAndroidVariant", "--check-only")
    assert result.returncode == 1
    # C001, and C011 for Autoware on main-side Android.
    assert "2 violation(s) in the receipt" in result.stderr and "Traceback" not in result.stderr


def test_the_configurator_projects_exactly_the_member_configurations() -> None:
    """The receipts evaluate the member configurations, the invalid fixture and the
    probes; the configurator projects only a configuration of the served model,
    one per committed projection, and never a fixture (#411 R5)."""
    from scripts import run_ple_authority as runner

    sources = {configuration["source"]
               for path in sorted(RECEIPTS.glob("*.receipt.json"))
               for model in json.loads(path.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
               for configuration in model["configurations"]}
    served = {source for source in sources if configurator.served_configuration({"source": source})}
    assert served == set(runner.CONFIGURATIONS) == set(PROJECTIONS)
    assert sources - served == set(runner.FIXTURES)
    assert len(served) == 9 and len(runner.FIXTURES) == 18


@pytest.mark.parametrize("name", ["radarOnlySensingProbe", "invalidSCOREAndroidVariant"])
def test_the_configurator_never_projects_a_fixture(name: str, tmp_path: Path) -> None:
    output = tmp_path / "projection.sysml"
    result = _run("--receipt", str(RECEIPTS / "sdv_product_line.receipt.json"), "--configuration", name,
                  "--output", str(output))
    assert result.returncode == 2, result.stderr
    assert f"'{name}' is a fixture of the receipt" in result.stderr and "Traceback" not in result.stderr
    assert not output.exists()


def test_the_configurator_checks_a_fixture_without_projecting_it() -> None:
    result = _run("--receipt", str(RECEIPTS / "sdv_product_line.receipt.json"), "--configuration",
                  "radarOnlySensingProbe", "--check-only")
    assert result.returncode == 0 and "the receipt replays" in result.stderr
    assert result.stdout == ""


def test_the_configurator_checks_without_writing(tmp_path: Path) -> None:
    output = tmp_path / "projection.sysml"
    result = _run("--receipt", str(RECEIPTS / "vehicle_execution_environments.receipt.json"), "--configuration",
                  "nxpZephyrVehicleTargetCandidate", "--check-only", "--output", str(output))
    assert result.returncode == 0 and "the receipt replays" in result.stderr
    assert not output.exists()


def test_the_configurator_refuses_a_receipt_that_does_not_hold(tmp_path: Path) -> None:
    """An edited verdict over the genuine elements does not reproduce; the writer never reads it."""
    shutil.copytree(RECEIPTS, tmp_path / "receipts")
    path = tmp_path / "receipts/vehicle_execution_environments.receipt.json"
    receipt = json.loads(path.read_text(encoding="utf-8"))
    receipt["evaluation"]["feature_models"][0]["configurations"][0]["derived_variants"][0]["variant"] = "other"
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    result = _run("--receipt", str(path), "--configuration", "nxpZephyrVehicleTargetCandidate")
    assert result.returncode == 2
    assert "the receipt does not hold" in result.stderr and "Traceback" not in result.stderr


def test_the_configurator_refuses_an_unknown_configuration() -> None:
    result = _run("--receipt", str(RECEIPTS / "sdv_product_line.receipt.json"), "--configuration", "noSuchOne")
    assert result.returncode == 2 and "holds 0 configurations named 'noSuchOne'" in result.stderr


@pytest.mark.parametrize("arguments", [
    ("--receipt", "receipt.json"),
    ("--configuration", "aebsAutowareLinuxLidarCamera"),
    ("--receipt", "receipt.json", "--configuration", "x", "--bof", "bill.yaml"),
    ("--receipt", "receipt.json", "--configuration", "x", "--feature-model", "catalogue.yaml"),
    ("--receipt", "receipt.json", "--configuration", "x", "--shared-assets-model", "assets.sysml"),
    ("--bof", "bill.yaml"),
])
def test_the_configurator_takes_a_receipt_and_a_configuration_only(arguments: tuple[str, ...]) -> None:
    """The YAML path retired at S7: a catalogue or a Bill-of-Features is a usage error."""
    result = _run(*arguments)
    assert result.returncode == 2 and "usage:" in result.stderr and "Traceback" not in result.stderr


# -- the receipt content (synthetic record) -----------------------------------------------------------


def _synthetic():
    features = [
        {"path": "stack", "name": "stack", "group": None, "members": []},
        {"path": "stack.os", "name": "os", "group": None, "members": ["stack.linux", "stack.qnx"]},
        {"path": "stack.linux", "name": "linux", "group": "stack.os", "members": []},
        {"path": "stack.qnx", "name": "qnx", "group": "stack.os", "members": []},
        {"path": "stack.sensors", "name": "sensors", "group": None,
         "members": ["stack.lidar", "stack.radar", "stack.camera"]},
        {"path": "stack.lidar", "name": "lidar", "group": "stack.sensors", "members": []},
        {"path": "stack.radar", "name": "radar", "group": "stack.sensors", "members": []},
        {"path": "stack.camera", "name": "camera", "group": "stack.sensors", "members": []},
        {"path": "stack.app", "name": "app", "group": None, "members": ["stack.alpha"]},
        {"path": "stack.alpha", "name": "alpha", "group": "stack.app", "members": []},
        {"path": "stack.extra", "name": "extra", "group": None, "members": []},
    ]
    model = {
        "features": features,
        "bindings": [{"binding": "osLinux", "feature": "stack.linux"}, {"binding": "osQNX", "feature": "stack.qnx"},
                     {"binding": "appAlpha", "feature": "stack.alpha"}],
        "derivations": [{"derivation": "adapterDerivation", "short_name": "D-ASSET-ADAPTER", "element_id": "d"}],
    }
    configuration = {
        "states": {"stack": "enabled", "stack.os": "enabled", "stack.linux": "omitted", "stack.qnx": "enabled",
                   "stack.sensors": "implied", "stack.lidar": "enabled", "stack.radar": "omitted",
                   "stack.camera": "enabled", "stack.app": "enabled", "stack.alpha": "enabled",
                   "stack.extra": "disabled"},
        # Sorted by variation, as the evaluator records them.
        "derived_variants": [
            {"variation": "adapter", "variant": "none", "rule": "r", "derivation": "D-ASSET-ADAPTER"},
            {"variation": "application", "variant": "alpha", "binding": "appAlpha"},
            {"variation": "osPlatform", "variant": "qnx", "binding": "osQNX"},
        ],
    }
    writer = {"explicit_optional_states": {"stack.extra": "disabled"}}
    return model, configuration, writer


def test_the_receipt_content_orders_the_variants_and_the_selections_outside_the_projection() -> None:
    """Bound variants by the tree order of their groups, derived ones after them; unbound groups, then
    optional features set explicitly, each labelled by its PLEML feature path and its members by name."""
    redefinitions, derived, annotations = configurator.receipt_projection_content(*_synthetic())
    assert redefinitions == [("osPlatform", "qnx"), ("application", "alpha"), ("adapter", "none")]
    assert derived == {"adapter": "D-ASSET-ADAPTER"}
    assert annotations == [("stack.sensors", "lidar, camera"), ("stack.extra", "disabled")]


def test_the_selections_outside_a_committed_projection_are_feature_paths_of_its_receipt() -> None:
    """Each label line of a committed projection names a feature of its receipt's feature model."""
    for document, projection in PROJECTIONS.items():
        receipt = json.loads(_receipt_of(document).read_text(encoding="utf-8"))
        [model] = [model for model in receipt["evaluation"]["feature_models"]
                   if document in {item["source"] for item in model["configurations"]}]
        [record] = [c for c in model["configurations"] if c["source"] == document]
        _assert_selection_labels(projection.read_text(encoding="utf-8"), model, record, prefix="- ")


def _assert_selection_labels(text: str, model: dict, record: dict, *, prefix: str) -> None:
    document = record["source"]
    states = record["states"]
    expected = {}
    for feature in model["features"]:
        path = feature["path"]
        if path.startswith("capabilities."):
            expected[path] = states[path]
        elif path == "sensingBoundary.perceptionSensors":
            expected[path] = ", ".join(member.split(".")[-1] for member in feature["members"]
                                       if states[member] in {"enabled", "implied"})
    heading = "Feature selections outside this projection (not resolved in SysML):\n"
    assert text.count(heading) == int(bool(expected)), document
    if expected:
        block = text.split(heading)[1].split("*/", 1)[0].rstrip()
        actual = {}
        for line in block.splitlines():
            row = re.fullmatch(rf"[ \t]*\* {prefix}(\S+) = (.+)", line)
            assert row is not None, (document, line)
            assert row[1] not in actual, (document, line)
            actual[row[1]] = row[2]
        assert actual == expected, document


# -- the provenance helpers of the writer ------------------------------------------------------------


def test_comment_data_cannot_close_the_generated_comment() -> None:
    """The writer escapes the description, the label, the source and the selections it prints; the
    provenance lines arrive escaped from the caller (``receipt_projection``)."""
    assert configurator.sysml_comment_text("safe */ } part def Injected {} /* trailing\x01") == (
        "safe * / } part def Injected {} / * trailing?")
    text = configurator.render_projection(
        "SafeVariant", "safe */\n} part def Injected {}\n/* trailing",
        {"package": "P", "owner": "Owner", "label": "platform-*/stack"}, [("part", "variant")], {"part": "D-*/"},
        [("group */", "a */ b")], ["provenance"], "source */")
    assert "safe * /" in text and "/ * trailing" in text and "platform-* /stack" in text
    assert "group * / = a * / b" in text and "variant (derived by D-* /)" in text and "from source * /." in text
    assert text.count("*/") == 2, text


def test_a_shared_asset_inside_the_repository_is_identified_by_its_bytes() -> None:
    path = ROOT / "textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml"
    blob = subprocess.check_output(["git", "-C", str(ROOT), "hash-object", "--stdin"],
                                   input=path.read_bytes()).decode().strip()
    assert configurator.shared_asset_baseline(path) == (
        f"git-blob:{blob}:textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml "
        "(content-addressed)")
    assert configurator.provenance_path(path) == "textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml"


def test_a_shared_asset_outside_the_repository_has_no_repository_baseline(tmp_path: Path) -> None:
    path = tmp_path / "source*" / "stack.sysml"
    path.parent.mkdir()
    path.write_text("package P {}\n", encoding="utf-8")
    assert configurator.shared_asset_baseline(path) == f"external:{path.resolve()} (content hash authoritative)"
    assert configurator.provenance_path(path) == str(path.resolve())
    assert "source* /stack.sysml" in configurator.sysml_comment_text(configurator.provenance_path(path))

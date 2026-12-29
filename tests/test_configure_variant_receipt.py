"""The configurator, the product-model projection writer of the PLEML receipts (ADR 0022).

The writer of ``tools/configure_variant.py`` generates the projection of one
configuration of a committed PLEML receipt after replaying it offline. Each
committed projection regenerates from its receipt byte for byte.
The ordering and labelling rules of the receipt content are unit-tested on a
synthetic record, and the provenance helpers of the writer on synthetic
files.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/configure_variant.py"
PLE = ROOT / "model-based-product-line-engineering"
RECEIPTS = PLE / "feature-models/receipts"
_SPEC = importlib.util.spec_from_file_location("_configure_variant_receipt_mode", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
configurator = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(configurator)


def _committed_projections() -> dict[str, Path]:
    """Each committed projection by the feature configuration its header names."""
    found = {}
    for projection in sorted((PLE / "product-models").glob("*.sysml")):
        match = re.search(r"^ \* Feature configuration: (\S+) \(", projection.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            found[match[1]] = projection
    return found


PROJECTIONS = _committed_projections()


def _receipt_of(document: str) -> Path:
    [path] = [path for path in sorted(RECEIPTS.glob("*.receipt.json"))
              if document in json.loads(path.read_text(encoding="utf-8"))["model_sources"]]
    return path


def _run(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True, cwd=ROOT,
                          check=False, timeout=120)


def test_nine_committed_projections_name_their_configuration() -> None:
    from scripts import run_ple_authority as runner

    assert sorted(PROJECTIONS) == sorted(runner.CONFIGURATIONS)


@pytest.mark.parametrize("document", sorted(PROJECTIONS), ids=lambda document: Path(document).stem)
@pytest.mark.parametrize("options", [(), ("--format", "legacy")], ids=["default", "legacy"])
def test_each_committed_projection_regenerates_from_its_receipt(document: str, tmp_path: Path, options) -> None:
    receipt = _receipt_of(document)
    output = tmp_path / "projection.sysml"
    result = _run("--receipt", str(receipt), "--configuration", document, "--output", str(output), *options)
    assert result.returncode == 0, result.stderr
    assert output.read_bytes() == PROJECTIONS[document].read_bytes()
    text = output.read_text(encoding="utf-8")
    assert f" * Receipt: {receipt.relative_to(ROOT).as_posix()}\n" in text
    assert f" * Feature configuration: {document} (" in text
    assert "projection from PLEML configuration receipt." in text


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
    assert result.stdout.count("  @FCFGB {") == 1
    assert f" * Feature configuration: {document} (" in result.stdout

    # Read the decisions directly, not through the writer's receipt adapter.
    models = json.loads(receipt.read_text(encoding="utf-8"))["evaluation"]["feature_models"]
    [record] = [c for model in models for c in model["configurations"] if c["source"] == document]
    expected = sorted(f"part :>> {v['variation']} = {v['variation']}::{v['variant']};"
                      for v in record["derived_variants"])
    code = re.sub(r"/\*.*?\*/", "", result.stdout, flags=re.DOTALL)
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
        paths = {feature["path"] for feature in model["features"]}
        text = projection.read_text(encoding="utf-8")
        block = text.split("Feature selections outside this projection (not resolved in SysML):\n", 1)
        if len(block) == 1:
            continue
        labels = re.findall(r"^   \*   (\S+) = ", block[1].split("   */", 1)[0], re.MULTILINE)
        assert labels and set(labels) <= paths, (document, set(labels) - paths)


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

"""INC-AEBS-010 Phase 9 configured-test-article guard tests."""

import re
from pathlib import Path

import pytest
import yaml

from sysml_shapes import braced_body, code_with_offsets, strip_comments

MODEL_DIR = Path("textual-notation-of-model/packages/shared-assets/verification")
CONFIG_SYSML = MODEL_DIR / "aebs_visualization_variability_configuration.sysml"
TEST_ARTICLE = Path(
    "implementation/aebs-aaos-sdv-visualization-bench/config/test-article.yaml"
)
#: The PLEML authority (ADR 0022).
PRODUCT_LINE_FEATURE_MODEL = Path(
    "model-based-product-line-engineering/feature-models/sdv_product_line.sysml"
)
REFERENCE_CONFIGURATION = Path(
    "model-based-product-line-engineering/feature-configurations/"
    "middleware_autoware_aaos_sdv_reference.sysml"
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_test_article_specializes_accepted_configured_member() -> None:
    config = " ".join(strip_comments(_read(CONFIG_SYSML)).split())
    article = yaml.safe_load(_read(TEST_ARTICLE))
    assert article["name"] == "AEBSAutowareAAOSSDVVisualizationTestArticle"
    assert f"part testArticle : {article['name']} {{" in config
    assert (
        "part def AEBSAutowareAAOSSDVVisualizationTestArticle"
        " :> MiddlewareAutowareAAOSSDVConfiguredMember" in config
    )
    assert ("dependency testArticleInheritsReferenceMember from testArticle "
            "to DE4SDV_MiddlewareAutowareAAOSSDVConfiguredMember::configuredMember;") in config


def test_runtime_and_preflight_owners_are_resolvable_model_paths() -> None:
    article = yaml.safe_load(_read(TEST_ARTICLE))
    physical = MODEL_DIR / "aebs_visualization_physical_software_realization.sysml"
    config = code_with_offsets(_read(CONFIG_SYSML))
    assert config.strip().startswith("package DE4SDV_AEBSVisualizationVariabilityConfiguration {")
    assert "private import DE4SDV_AEBSVisualizationPhysicalSoftwareRealization::*;" in config
    owners = [
        article["system2_instrumentation"]["visualization_chain"]["sysml_owner"],
        article["preflight_gates"]["sysml_owner"],
    ]
    assert owners == [physical.as_posix(), physical.as_posix()]
    assert physical.is_file()


def test_no_new_product_feature_in_the_product_line_feature_model() -> None:
    """The System 2 instrument is not a selectable vehicle feature."""
    text = "\n".join(
        _read(path)
        for path in sorted(PRODUCT_LINE_FEATURE_MODEL.parent.glob("*.sysml"))
    )
    assert "AEBS" in text  # existing capability entries remain
    assert "visualization" not in text.lower(), "the visualization must not appear as a product-line feature"


def test_reference_configuration_untouched_by_visualization() -> None:
    """The reference feature configuration selects nothing for the visualization."""
    assert "visualization" not in _read(REFERENCE_CONFIGURATION).lower()


def test_original_reuse_decision_is_qualified_by_the_later_scope_change() -> None:
    config = _read(CONFIG_SYSML)
    source = braced_body(config, "item reusedBoFSource : SourceContributionRecord")
    projection = braced_body(config, "item reusedProductProjection : SourceContributionRecord")
    assert "No duplicate configuration is created" in " ".join(source.replace("*", " ").split())
    assert "was not regenerated" in " ".join(projection.replace("*", " ").split())
    note = " ".join(config.split("comment about reusedProductProjection, testArticle,")[1].replace("*", " ").split())
    assert "the inherited selections are unchanged, no longer hold" in note
    assert "test article ran the display-capable sdv_ivi_cf guest" in note


def test_test_article_declares_deployed_chain_and_aebs_baseline() -> None:
    config = " ".join(strip_comments(_read(CONFIG_SYSML)).split())
    article = braced_body(config, "part def AEBSAutowareAAOSSDVVisualizationTestArticle")
    assert "part visualizationChain : AEBSVisualizationSoftwareRealization" in article
    assert "part aebsCapabilityBaseline" in article
    assert ("dependency testArticleDeploysVisualizationChain from testArticle "
            "to DE4SDV_AEBSVisualizationPhysicalSoftwareRealization::physicalSystem;") in config


def _check_runtime_bindings(config: str, entries: list[dict]) -> None:
    """The planned article must bind each obligation once, at its declared phase."""
    ids = [f"AO-AEBS-010-{n:03d}" for n in range(1, 10)]
    assert sorted(entry["id"] for entry in entries) == ids
    code = code_with_offsets(config)
    owners = set()
    modeled = {}
    for usage in re.finditer(r"\bpart (\w+) : VisualizationRuntimeBinding \{", code):
        assert usage[1] not in owners, usage[1]
        owners.add(usage[1])
        assert code.count("{", 0, usage.start()) - code.count("}", 0, usage.start()) == 1, usage[1]
        body = config[usage.end():code.index("}", usage.end())]
        identity = re.match(r"\s*doc\s*/\*\s*(AO-AEBS-010-\d{3}):", body)
        assert identity and identity[1] not in modeled, usage[1]
        modeled[identity[1]] = sorted(re.findall(r'attribute :>> (\w+) = "([^"]*)";', strip_comments(body)))
    assert sorted(modeled) == ids
    for entry in entries:
        fields = [("bindingName", entry["name"]), ("pinnedAt", entry["pinned_at"])]
        if "value" in entry:
            # The article gives the scenario relative to the 009B bench.
            value = entry["value"]
            if entry["name"] == "bench_scenario":
                assert value == "config/scenario-009b-moving-vehicle-target.yaml", "009B scenario"
                value = Path(value).name
            fields.append(("bindingValue", value))
        assert modeled[entry["id"]] == sorted(fields), entry["id"]


def test_all_nine_runtime_bindings_modeled() -> None:
    _check_runtime_bindings(_read(CONFIG_SYSML), yaml.safe_load(_read(TEST_ARTICLE))["runtime_bindings"])


def test_swapped_binding_names_do_not_count_as_coverage() -> None:
    entries = yaml.safe_load(_read(TEST_ARTICLE))["runtime_bindings"]
    stale, restore = [next(row for row in entries if row["id"] == f"AO-AEBS-010-{n:03d}") for n in (5, 6)]
    stale["name"], restore["name"] = restore["name"], stale["name"]
    with pytest.raises(AssertionError, match="AO-AEBS-010-00[56]"):
        _check_runtime_bindings(_read(CONFIG_SYSML), entries)


def test_local_scenario_copy_is_not_the_009b_binding() -> None:
    entries = yaml.safe_load(_read(TEST_ARTICLE))["runtime_bindings"]
    [scenario] = [row for row in entries if row["name"] == "bench_scenario"]
    scenario["value"] = "visualization/" + Path(scenario["value"]).name
    with pytest.raises(AssertionError, match="009B scenario"):
        _check_runtime_bindings(_read(CONFIG_SYSML), entries)


def test_source_reuse_excludes_local_scenario_and_evidence_copies() -> None:
    article = braced_body(_read(CONFIG_SYSML), "part testArticle :")
    assert "Do not copy the coordinator, scenario or evidence" in article


def test_freshness_targets_are_provisional_not_execution_pins() -> None:
    config = _read(CONFIG_SYSML)
    for name, target in (("bindStaleTimeout", "1.0 s"), ("bindRestoreStreak", "3 consecutive valid frames")):
        body = braced_body(config, f"part {name} : VisualizationRuntimeBinding")
        assert f"Planning target only: {target}." in body
        assert "bindingValue" not in code_with_offsets(body)


def test_mw010_transport_port_stays_unreused() -> None:
    config = _read(CONFIG_SYSML)
    assert "INC-MW-010 port is not reused" in config
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    port_binding = next(
        entry
        for entry in yaml_data["runtime_bindings"]
        if entry["name"] == "visualization_transport_port"
    )
    assert port_binding["constraint"] == "new_port_not_inc_mw_010_port"


def test_pinned_autoware_revision_carried_through() -> None:
    revision = "f603d8759c92fb2f423f1544844e13086d79ad09"
    config = _read(CONFIG_SYSML)
    test_article = _read(TEST_ARTICLE)
    assert revision in config
    assert revision in test_article


def test_bench_scenario_bound() -> None:
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    scenario = next(
        entry
        for entry in yaml_data["runtime_bindings"]
        if entry["name"] == "bench_scenario"
    )
    assert scenario["value"] == "config/scenario-009b-moving-vehicle-target.yaml"
    assert Path("implementation/aebs-autoware-nominal-vehicle-target-bench", scenario["value"]).exists()


def test_preflight_gates_remain_planned_not_executed() -> None:
    config = _read(CONFIG_SYSML)
    assert "realizationKillGate" not in config  # owned by the Phase 8 slice
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    assert yaml_data["preflight_gates"]["status"] == "planned_not_executed"
    assert len(yaml_data["preflight_gates"]["gates"]) == 6


def test_product_selections_inherited_unchanged() -> None:
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    inherited = yaml_data["inherits_product_configuration"]
    assert inherited["reused_unchanged"] is True
    assert inherited["source"] == REFERENCE_CONFIGURATION.as_posix()
    assert REFERENCE_CONFIGURATION.is_file()
    # The test article must not add its own product-level selections.
    assert "selections:" not in _read(TEST_ARTICLE)


def test_note_records_the_display_of_adr_0026() -> None:
    """ADR 0026: MW-CONFIG-001 selects the HMI display since the scope
    revision; the System 2 classification of the visualization stays."""
    flat = " ".join(_read(CONFIG_SYSML).replace("*", " ").split())
    for phrase in (
        "Until the scope revision of ADR 0026, MW-CONFIG-001 selected no"
        " HMI display.",
        "Since that revision it selects the HMI display, common content of"
        " every member, which it holds in its AAOS SDV guest, and its"
        " configured member still models a headless guest"
        " (gapHmiAAOSIntegratedGuestDisplay of INC-HMI-001).",
        "ADR 0026 does not change the System 2 classification of the"
        " visualization of this slice.",
    ):
        assert phrase in flat, phrase
    assert "and MW-CONFIG-001 selects no HMI display" not in flat


def test_claim_boundary_is_configuration_only() -> None:
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    assert yaml_data["evidence"] == {"status": "planned", "artifacts": []}
    boundary = " ".join(yaml_data["claim_boundary"].split())
    assert "Planned test-article configuration only" in boundary
    assert "no product feature is added to any Bill-of-Features" in boundary
    article = braced_body(_read(CONFIG_SYSML), "part testArticle : AEBSAutowareAAOSSDVVisualizationTestArticle")
    assert "AEBS-CONFIG-010-001. Planned test-article configuration" in article
    assert "it proves no runtime interoperability" in article


def test_container_digest_uses_the_009b_lock_not_a_visualization_copy() -> None:
    entries = yaml.safe_load(_read(TEST_ARTICLE))["runtime_bindings"]
    [binding] = [row for row in entries if row["name"] == "autoware_container_digest"]
    assert binding["source"] == "implementation/aebs-autoware-nominal-vehicle-target-bench/runtime-lock.yaml"
    assert Path(binding["source"]).is_file()
    assert not (TEST_ARTICLE.parents[1] / "runtime-lock.yaml").exists()

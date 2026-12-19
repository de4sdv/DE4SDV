"""INC-AEBS-010 Phase 9 configured-test-article guard tests."""

from pathlib import Path

import pytest
import yaml

MODEL_DIR = Path("textual-notation-of-model/packages/shared-assets/verification")
PILOT = Path(
    "methodologies/sysmod-sysmlv2/pilots/aebs-010-visualization-configuration.yaml"
)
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
    config = _read(CONFIG_SYSML)
    assert (
        "part def AEBSAutowareAAOSSDVVisualizationTestArticle"
        " :> MiddlewareAutowareAAOSSDVConfiguredMember" in config
    )
    assert (
        "dependency testArticleInheritsReferenceMember" in config
    )
    assert "to DE4SDV_MiddlewareAutowareAAOSSDVConfiguredMember::configuredMember;" in config


def test_runtime_and_preflight_owners_are_resolvable_model_paths() -> None:
    pilot = yaml.safe_load(_read(PILOT))
    article = yaml.safe_load(_read(TEST_ARTICLE))
    physical = MODEL_DIR / "aebs_visualization_physical_software_realization.sysml"
    owners = [
        pilot["runtime_bindings"]["sysml_owner"],
        article["system2_instrumentation"]["visualization_chain"]["sysml_owner"],
        article["preflight_gates"]["sysml_owner"],
    ]
    assert owners == [path.as_posix() for path in (CONFIG_SYSML, physical, physical)]
    assert all(Path(path).is_file() for path in owners)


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


def test_configuration_reuses_projection_without_regeneration() -> None:
    config = _read(CONFIG_SYSML)
    assert "item reusedProductProjection : SourceContributionRecord" in config
    assert "was not" in config and "regenerated" in config
    yaml_data = yaml.safe_load(_read(PILOT))
    assert yaml_data["configuration_decision"]["no_duplicate_bof"] is True
    assert yaml_data["configuration_decision"]["no_new_product_feature"] is True


def test_test_article_declares_deployed_chain_and_aebs_baseline() -> None:
    config = _read(CONFIG_SYSML)
    assert "part visualizationChain : AEBSVisualizationSoftwareRealization" in config
    assert "part aebsCapabilityBaseline" in config
    assert (
        "dependency testArticleDeploysVisualizationChain" in config
    )
    assert (
        "to DE4SDV_AEBSVisualizationPhysicalSoftwareRealization::physicalSystem;" in config
    )


@pytest.mark.parametrize(
    "binding_id",
    [f"AO-AEBS-010-{number:03d}" for number in range(1, 10)],
)
def test_all_nine_runtime_bindings_modeled(binding_id: str) -> None:
    config = _read(CONFIG_SYSML)
    assert binding_id in config
    yaml_data = yaml.safe_load(_read(TEST_ARTICLE))
    binding_ids = {entry["id"] for entry in yaml_data["runtime_bindings"]}
    assert binding_id in binding_ids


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
    yaml_data = yaml.safe_load(_read(PILOT))
    boundary = yaml_data["claim_boundary"]
    assert "Planned test-article configuration only" in boundary
    assert "No product feature is added to any Bill-of-Features" in boundary


def test_yaml_model_artifact_paths_exist() -> None:
    data = yaml.safe_load(_read(PILOT))
    for artifact in data["model_artifacts"]:
        assert Path(artifact["path"]).exists(), artifact["path"]


def test_implementation_root_deferred_artifacts_absent() -> None:
    yaml_data = yaml.safe_load(_read(PILOT))
    root = Path(yaml_data["implementation_artifacts"]["planned_root"])
    for deferred in yaml_data["implementation_artifacts"]["deferred_to_implementation_slice"]:
        assert not (root / deferred).exists(), (
            f"{deferred} belongs to the implementation slice, not this one"
        )

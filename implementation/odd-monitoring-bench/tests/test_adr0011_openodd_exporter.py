"""Unit and negative-invariant tests for the ADR 0011 SysML-to-ASAM OpenODD 1.0.0 JSON exporter."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402


class _FakeApiClient:
    def __init__(self, elements: list[dict]) -> None:
        self._elements = elements
        self.paths: list[str] = []

    def get_all(self, path: str) -> list[dict]:
        self.paths.append(path)
        return self._elements


def test_exporter_projects_deterministic_openodd_json_and_runtime_configs_from_bundle_and_api(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    bundle_path = tmp_path / "model-export.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")

    out_bundle = tmp_path / "out_bundle"
    res_bundle = exporter.export_all(
        exporter.load_model_from_export_bundle(bundle_path),
        out_dir=out_bundle,
        emit_runtime_configs=True,
    )

    fake_api = _FakeApiClient(bundle["elements"])
    out_api = tmp_path / "out_api"
    res_api = exporter.export_all(
        exporter.load_model_from_api(
            api_url="https://api.example.invalid",
            project_id="proj-1",
            commit_id=bundle["git_commit"],
            client=fake_api,  # type: ignore[arg-type]
        ),
        out_dir=out_api,
        emit_runtime_configs=True,
    )

    assert fake_api.paths == [f"/projects/proj-1/commits/{bundle['git_commit']}/elements"]
    assert res_bundle["openodd_sha256"] == res_api["openodd_sha256"]
    assert (out_bundle / "highway_corridor.openodd.json").read_bytes() == (
        out_api / "highway_corridor.openodd.json"
    ).read_bytes()

    openodd = json.loads((out_bundle / "highway_corridor.openodd.json").read_text(encoding="utf-8"))
    assert openodd["schema"] == "de4sdv.openodd.projected_ruleset.v1"
    assert openodd["openodd_version"] == "1.0.0"
    assert openodd["odd_type"] == "restrictive"
    inc_and = openodd["modules"]["european_divided_highway_corridor_odd"]["INCLUDE_AND"]
    assert inc_and["scenery.roadway_class"] == ["motorway", "dividedHighway"]
    assert inc_and["environmental_conditions.visibility_range_m"]["value"] == 150.0
    assert inc_and["dynamic_elements.ego_speed_kmh"]["value"] == 113.0
    assert openodd["runtime_supervision"]["freshness_ceiling_ms"] == 200
    assert openodd["runtime_supervision"]["recovery_window_min_ms"] == 3000
    assert openodd["runtime_supervision"]["recovery_window_max_ms"] == 3500

    # All 11 runtime JSON files emitted cleanly under runtime/ (never committed to git).
    assert len(res_bundle["runtime_files"]) == 11
    lm = json.loads((out_bundle / "runtime" / "launch_manager_config_odd.json").read_text(encoding="utf-8"))
    assert [a["name"] for a in lm["applications"]] == [
        "odd_ruleset_and_identity_service",
        "odd_someipd",
        "odd_gatewayd",
        "odd_compliance_monitor",
    ]
    assert lm["applications"][2]["depends_on"] == ["odd_someipd"]
    assert lm["applications"][3]["depends_on"] == ["odd_gatewayd"]

    # ReferenceSubsetting FeatureChaining resolved verbatim from KerML graph.
    topo = json.loads((out_bundle / "runtime" / "odd_bench_topology.json").read_text(encoding="utf-8"))
    assert topo["processes"][0]["realizedElement"] == (
        "oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddRulesetAndIdentityService"
    )
    assert topo["guestNotification"]["realizedIVIPresentation"] == (
        "oddMonitoringPhysicalSystem.oddIVIGuest.oddStatusPresentation"
    )
    assert len(topo["verificationCases"]) == 13
    roles = topo["configurationRoles"]
    packages = Path("textual-notation-of-model/packages")
    local = packages / "features/odd"
    design = packages / "shared-assets/adas-ad"
    cases = packages / "shared-assets/verification"
    expected = [
        ("framingModelConfigRole", "sysml_framing", local / "odd_monitoring_framing.sysml"),
        ("operationalDomainModelConfigRole", "sysml_operational_domain_types", packages / "architecture/operational_domain.sysml"),
        ("operationalContextModelConfigRole", "sysml_operational_context", design / "odd_monitoring_operational_context.sysml"),
        ("needsRequirementsModelConfigRole", "sysml_needs_and_requirements", design / "odd_monitoring_needs_requirements.sysml"),
        ("functionalArchitectureModelConfigRole", "sysml_functional_architecture",
         design / "odd_monitoring_functional_architecture.sysml"),
        ("logicalArchitectureModelConfigRole", "sysml_logical_architecture", design / "odd_monitoring_logical_architecture.sysml"),
        ("physicalSoftwareModelConfigRole", "sysml_physical_software_realization",
         design / "odd_monitoring_physical_software_realization.sysml"),
        ("variabilityConfigRole", "sysml_variability_configuration", local / "odd_monitoring_variability_configuration.sysml"),
        ("verificationEvidenceModelConfigRole", "sysml_verification_and_bench_topology",
         cases / "odd_monitoring_verification_evidence.sysml"),
        ("openOddExporterConfigRole", "adr0011_openodd_json_exporter", Path("scripts/export_odd_openodd_json.py")),
        ("benchContractsConfigRole", "wire_payload_contracts",
         Path("implementation/odd-monitoring-bench/contracts/include/de4sdv/odd_bench/payloads.hpp")),
    ]
    assert [(r["partName"], r["roleName"], r["repoPath"]) for r in roles] == [
        (part, role, path.as_posix()) for part, role, path in expected
    ]
    assert all((ROOT / path).is_file() for _, _, path in expected)


def test_zero_committed_json_or_yaml_artifacts_under_odd_monitoring_bench() -> None:
    assert exporter.find_stray_committed_artifacts(ROOT) == []
    assert exporter.main(["--verify-no-committed-artifacts"]) == 0


@pytest.mark.parametrize(
    ("label", "kwargs"),
    [
        ("inverted_launch_order", {"process_overrides": {"gatewaydDeployment": {"launchOrder": 2}, "someipdDeployment": {"launchOrder": 3}}}),
        ("forbidden_aebs_publish", {"process_overrides": {"complianceMonitorAppDeployment": {"publishedServiceIds": [7423, 7310]}}}),
        ("undersized_lola_slots_7420", {"event_overrides": {"rulesetBoundsEventBinding": {"numberOfSampleSlots": 10}}}),
        ("undersized_lola_slots_7424", {"event_overrides": {"statusNotificationEventBinding": {"numberOfSampleSlots": 20}}}),
        ("someip_collision_0x4df1", {"guest_overrides": {"someIpServiceIdHex": "0x4df1", "someIpServiceIdDecimal": 19953}}),
        ("someip_collision_uppercase_0x4DF1", {"guest_overrides": {"someIpServiceIdHex": "0x4DF1", "someIpServiceIdDecimal": 19953}}),
        ("someip_tcp_port_collision_30511", {"guest_overrides": {"someIpTcpPort": 30511}}),
        ("negative_evaluation_deadline", {"ruleset_overrides": {"evaluationDeadlineMs": -5}}),
        ("silence_deadline_not_gt_freshness", {"ruleset_overrides": {"silenceDisengageDeadlineMs": 200}}),
        ("unknown_in_allowed_roadway", {"ruleset_overrides": {"allowedRoadwayClasses": ["motorway", "unknown"]}}),
        ("non_fail_closed_startup_state", {"ruleset_overrides": {"startupComplianceState": "inODD"}}),
        ("unknown_published_service_id_9999", {"process_overrides": {"complianceMonitorAppDeployment": {"publishedServiceIds": [7423, 9999]}}}),
        ("weather_ruleset_mismatch", {"weather_overrides": {"denseFogPreset": {"expectedInOdd": True}}}),
        ("schedule_count_mismatch", {"schedule_overrides": {"totalJudgedRuns": 20}}),
        ("recovery_window_inverted", {"ruleset_overrides": {"recoveryWindowMinimumMs": 4000, "recoveryWindowMaximumMs": 3500}}),
    ],
)
def test_exporter_fails_closed_on_invariant_violations(label: str, kwargs: dict) -> None:
    bundle = build_synthetic_export_bundle(**kwargs)
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    with pytest.raises(exporter.ProjectionError):
        exporter.extract_odd_projection(src)


def test_plan_campaign_dry_run_emits_21_run_town06_plan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bundle = build_synthetic_export_bundle()
    bundle_path = tmp_path / "model-export.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    runner_dir = ROOT / "implementation" / "odd-monitoring-bench" / "runner"
    if str(runner_dir) not in sys.path:
        sys.path.insert(0, str(runner_dir))
    import plan_campaign  # noqa: E402

    rc = plan_campaign.main(["--export-bundle", str(bundle_path)])
    assert rc == 0
    plan_doc = json.loads(capsys.readouterr().out)
    assert plan_doc["mode"] == "offline_dry_run_only"
    assert plan_doc["cloud_spend_eur"] == 0.0
    assert plan_doc["total_judged_runs"] == 21
    assert len(plan_doc["runs"]) == 21


def test_vsomeip_someipd_config_preserves_service_before_events_key_order(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    exporter.export_all(src, out_dir=tmp_path, emit_runtime_configs=True)

    vsomeip_path = tmp_path / "runtime" / "vsomeip_someipd_odd.json"
    raw = vsomeip_path.read_text(encoding="utf-8")
    svc_block = raw[raw.index('"services"'):]
    pos_service = svc_block.index('"service"')
    pos_instance = svc_block.index('"instance"')
    pos_reliable = svc_block.index('"reliable"')
    pos_events = svc_block.index('"events"')
    pos_eventgroups = svc_block.index('"eventgroups"')
    assert pos_service < pos_instance < pos_reliable < pos_events < pos_eventgroups

    parsed = json.loads(raw)
    svc = parsed["services"][0]
    assert svc["service"] == "0x4df4"
    assert svc["instance"] == "0x0001"
    assert svc["reliable"] == "30514"
    assert svc["events"] == [{"event": "0x8001", "is_field": "false", "is_reliable": "true"}]
    assert svc["eventgroups"] == [{"eventgroup": "0x0001", "events": ["0x8001"]}]

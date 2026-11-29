"""Tests for SC-EE-001..004 campaign schedule, fault-window rules, and dry-run runner."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from runner.fault_schedule import CampaignRunSpec, build_canonical_campaign
from runner.run_ee_campaign import REQUIRED_CONFIG_FILES, build_campaign_plan, main


def test_canonical_campaign_covers_both_routes_all_four_scenarios_and_all_faults() -> None:
    runs = build_canonical_campaign(command_count=50, inject_after_seq=10)
    assert len(runs) == 12
    assert {r.route for r in runs} == {"zoneControllerRoute", "directLinkRoute"}
    assert {r.scenario_id for r in runs} == {"SC-EE-001", "SC-EE-002", "SC-EE-003", "SC-EE-004"}
    for r in runs:
        if r.fault_kind in ("none", "repetition"):
            assert not r.expects_stop_response
        else:
            assert r.expects_stop_response


def test_fault_schedule_rejects_invalid_injection_windows_and_cross_route_links() -> None:
    # Fault before first valid command (seq=0) must fail.
    with pytest.raises(ValueError, match="first valid command"):
        CampaignRunSpec(
            run_id="bad_seq0",
            route="zoneControllerRoute",
            scenario_id="SC-EE-003",
            scenario_enum="commandFaultOnRoute",
            fault_kind="loss",
            target_link="eeActuationZoneCANFDBus",
            inject_after_seq=0,
            command_count=20,
        ).validate()

    # Fault with < 500 ms margin before run end must fail.
    with pytest.raises(ValueError, match="margin"):
        CampaignRunSpec(
            run_id="bad_margin",
            route="directLinkRoute",
            scenario_id="SC-EE-003",
            scenario_enum="commandFaultOnRoute",
            fault_kind="delay_300ms",
            target_link="eeDirectCANFDLink",
            inject_after_seq=16,  # 1600 ms vs 2000 ms run_duration -> 400 ms < 500 ms
            command_count=20,
        ).validate()

    # Direct-route run targeting zone bus must fail.
    with pytest.raises(ValueError, match="does not belong"):
        CampaignRunSpec(
            run_id="bad_link",
            route="directLinkRoute",
            scenario_id="SC-EE-004",
            scenario_enum="linkDownOnRoute",
            fault_kind="link_down",
            target_link="eeActuationZoneCANFDBus",
            inject_after_seq=5,
            command_count=20,
        ).validate()


def test_campaign_runner_dry_run_emits_deterministic_plan_and_refuses_unmanaged_live_mode(
    tmp_path: Path,
) -> None:
    out_plan = tmp_path / "plan.json"
    rc = main(["--dry-run", "--s1-sha256", "a" * 64, "--out-plan", str(out_plan)])
    assert rc == 0
    plan = json.loads(out_plan.read_text(encoding="utf-8"))
    assert plan["increment"] == "INC-EE-001"
    assert plan["configurationIdentity"] == "EE-CONFIG-001"
    assert plan["runCount"] == 12
    assert set(plan["configDigests"]) == set(REQUIRED_CONFIG_FILES)
    assert plan["scoreOverlay"]["scoreCommunicationVersion"] == "0.6.0"

    # Without --dry-run, exits non-zero (fail closed outside authorized host session).
    assert main(["--s1-sha256", "a" * 64, "--out-plan", str(out_plan)]) == 2
    assert build_campaign_plan(s1_stream_sha256="a" * 64)["runCount"] == 12

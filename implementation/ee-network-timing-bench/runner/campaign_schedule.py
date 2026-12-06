"""Authoritative 24-run Phase 5 paired campaign schedule for INC-EE-002.

Fulfills ``routingConfigRole`` declared in ``eeTimedBenchRuntimeTopology``.
Projects route topology, shaping mode, clock test conditions, competing load
bounds, and exact run cardinality directly from SysML v2:

- 1 ``SC-EE-008`` zone-route shaped competing-load run (paired with ``SC-EE-010``)
- 1 ``SC-EE-010`` zone-route unshaped control run (differing solely in ``shapingMode``)
- 1 ``SC-EE-009`` direct-route concurrent-backbone-load run
- 6 ``SC-EE-011`` clock-sync & beyond-tolerance offset runs (2 routes x 3 conditions)
- 15 ``SC-EE-012`` single-link fault runs (3 active links x 5 fault kinds)
Total = 24 judged runs.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path
import sys
from typing import Any

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]

ZONE_ROUTE = "zoneControllerRoute"
DIRECT_ROUTE = "directLinkRoute"

SHAPED = "shapedStrictPriority"
UNSHAPED = "unshapedBaseline"

CLOCK_SYNC = "synchronizedBoundedDrift"
CLOCK_PLUS_150 = "offsetInjectedPlus150Ms"
CLOCK_MINUS_150 = "offsetInjectedMinus150Ms"

FAULT_KINDS: tuple[str, ...] = (
    "loss",
    "delay_300ms",
    "repetition",
    "corruption",
    "link_down",
)

ACTIVE_FAULT_LINKS: tuple[tuple[str, str], ...] = (
    (ZONE_ROUTE, "eeTimedEthernetBackbone"),
    (ZONE_ROUTE, "eeTimedActuationZoneCANFDBus"),
    (DIRECT_ROUTE, "eeTimedDirectCANFDLink"),
)


def _load_projector(repo_root: Path = REPO_ROOT) -> Any:
    mod_name = "_de4sdv_generate_ee_timed_bench_artifacts"
    script_path = (repo_root / "scripts" / "generate_ee_timed_bench_artifacts.py").resolve()
    cached = sys.modules.get(mod_name)
    if cached is not None and Path(getattr(cached, "__file__", "")).resolve() == script_path:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load INC-EE-002 SysML projector at {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


@dataclass(frozen=True)
class TimedCampaignRunSpec:
    run_id: str
    scenario: str
    scenario_code: str
    route: str
    shaping_mode: str
    clock_condition: str
    fault_kind: str
    target_link: str
    paired_control_run_id: str
    command_count: int
    command_cadence_ms: int
    inject_after_seq: int
    clock_offset_ms: float
    delay_fault_ms: int
    active_hops: tuple[str, ...]
    background_hops: tuple[str, ...]

    @property
    def run_duration_ms(self) -> int:
        # Phase 5 Run: first command until 100 ms after last command.
        return self.command_count * self.command_cadence_ms + 100

    @property
    def injection_time_ms(self) -> int:
        if self.fault_kind == "none" and self.clock_offset_ms == 0.0:
            return -1
        return self.inject_after_seq * self.command_cadence_ms

    @property
    def expects_stop_response(self) -> bool:
        if self.clock_condition in (CLOCK_PLUS_150, CLOCK_MINUS_150):
            return True
        # Phase 5 REQ-EE-022: single loss or corruption causes the next command
        # (ref + 2) to fail sequence check, leaving >= 200 ms absence and latching stop.
        return self.fault_kind in ("loss", "corruption", "delay_300ms", "link_down")

    @property
    def backbone_link_down(self) -> bool:
        return self.fault_kind == "link_down" and self.target_link == "eeTimedEthernetBackbone"


def build_canonical_timed_campaign(
    *,
    repo_root: Path = REPO_ROOT,
    command_count: int | None = None,
    inject_after_seq: int = 40,
) -> tuple[TimedCampaignRunSpec, ...]:
    """Build the canonical 24-run Phase 5 paired campaign directly from SysML v2."""
    topo = _load_projector(repo_root).build_topology_dict(repo_root)
    load_prof = topo["competingLoadProfile"]
    clock_prof = topo["clockSyncProfile"]
    sched = topo["campaignSchedule"]

    n_cmds = int(load_prof["commandCountPerRun"]) if command_count is None else int(command_count)
    cadence_ms = int(load_prof["commandCadenceMs"])
    delay_ms = int(sched["delayFaultMs"])
    offset_mag = float(clock_prof["injectedOffsetMagnitudeMs"])

    if n_cmds < 200:
        raise ValueError(f"Phase 5 judged runs require >= 200 driving commands, got {n_cmds}")
    if inject_after_seq < 5 or inject_after_seq >= n_cmds - 10:
        raise ValueError(f"inject_after_seq={inject_after_seq} out of safe range for {n_cmds} commands")

    routes_map: dict[str, tuple[str, ...]] = {
        k: tuple(v) for k, v in topo["routes"].items()
    }
    bg_hops = tuple(topo["backgroundPath"])

    runs: list[TimedCampaignRunSpec] = [
        # 1. SC-EE-008: zone route shaped competing load (paired with SC-EE-010)
        TimedCampaignRunSpec(
            run_id="sc008_zone_shaped",
            scenario="zoneRouteShapedLoad",
            scenario_code="SC-EE-008",
            route=ZONE_ROUTE,
            shaping_mode=SHAPED,
            clock_condition=CLOCK_SYNC,
            fault_kind="none",
            target_link="none",
            paired_control_run_id="sc010_zone_unshaped_control",
            command_count=n_cmds,
            command_cadence_ms=cadence_ms,
            inject_after_seq=0,
            clock_offset_ms=0.0,
            delay_fault_ms=0,
            active_hops=routes_map[ZONE_ROUTE],
            background_hops=bg_hops,
        ),
        # 2. SC-EE-010: paired zone route unshaped baseline control (sole difference: shapingMode)
        TimedCampaignRunSpec(
            run_id="sc010_zone_unshaped_control",
            scenario="zoneRouteUnshapedControl",
            scenario_code="SC-EE-010",
            route=ZONE_ROUTE,
            shaping_mode=UNSHAPED,
            clock_condition=CLOCK_SYNC,
            fault_kind="none",
            target_link="none",
            paired_control_run_id="sc008_zone_shaped",
            command_count=n_cmds,
            command_cadence_ms=cadence_ms,
            inject_after_seq=0,
            clock_offset_ms=0.0,
            delay_fault_ms=0,
            active_hops=routes_map[ZONE_ROUTE],
            background_hops=bg_hops,
        ),
        # 3. SC-EE-009: direct route under concurrent Ethernet backbone load
        TimedCampaignRunSpec(
            run_id="sc009_direct_backbone_load",
            scenario="directRouteBackboneLoad",
            scenario_code="SC-EE-009",
            route=DIRECT_ROUTE,
            shaping_mode=SHAPED,
            clock_condition=CLOCK_SYNC,
            fault_kind="none",
            target_link="none",
            paired_control_run_id="none",
            command_count=n_cmds,
            command_cadence_ms=cadence_ms,
            inject_after_seq=0,
            clock_offset_ms=0.0,
            delay_fault_ms=0,
            active_hops=routes_map[DIRECT_ROUTE],
            background_hops=bg_hops,
        ),
    ]

    # 4..9. SC-EE-011: 2 routes x 3 clock conditions = 6 runs
    clock_specs: tuple[tuple[str, str, float], ...] = (
        (CLOCK_SYNC, "sync", 0.0),
        (CLOCK_PLUS_150, "plus150ms", +offset_mag),
        (CLOCK_MINUS_150, "minus150ms", -offset_mag),
    )
    for route, route_tag in ((ZONE_ROUTE, "zone"), (DIRECT_ROUTE, "direct")):
        for clock_cond, cond_tag, offset_ms in clock_specs:
            runs.append(
                TimedCampaignRunSpec(
                    run_id=f"sc011_{route_tag}_{cond_tag}",
                    scenario="clockSyncAndOffsetUnderLoad",
                    scenario_code="SC-EE-011",
                    route=route,
                    shaping_mode=SHAPED,
                    clock_condition=clock_cond,
                    fault_kind="none",
                    target_link="none",
                    paired_control_run_id="none",
                    command_count=n_cmds,
                    command_cadence_ms=cadence_ms,
                    inject_after_seq=inject_after_seq if offset_ms != 0.0 else 0,
                    clock_offset_ms=offset_ms,
                    delay_fault_ms=0,
                    active_hops=routes_map[route],
                    background_hops=bg_hops,
                )
            )

    # 10..24. SC-EE-012: 3 active links x 5 fault kinds = 15 runs
    link_tags = {
        "eeTimedEthernetBackbone": "backbone",
        "eeTimedActuationZoneCANFDBus": "zone_can",
        "eeTimedDirectCANFDLink": "direct_can",
    }
    for route, target_link in ACTIVE_FAULT_LINKS:
        route_tag = "zone" if route == ZONE_ROUTE else "direct"
        ltag = link_tags[target_link]
        for fault_kind in FAULT_KINDS:
            runs.append(
                TimedCampaignRunSpec(
                    run_id=f"sc012_{route_tag}_{ltag}_{fault_kind}",
                    scenario="faultOrUntimelyUnderLoad",
                    scenario_code="SC-EE-012",
                    route=route,
                    shaping_mode=SHAPED,
                    clock_condition=CLOCK_SYNC,
                    fault_kind=fault_kind,
                    target_link=target_link,
                    paired_control_run_id="none",
                    command_count=n_cmds,
                    command_cadence_ms=cadence_ms,
                    inject_after_seq=inject_after_seq,
                    clock_offset_ms=0.0,
                    delay_fault_ms=delay_ms if fault_kind == "delay_300ms" else 0,
                    active_hops=routes_map[route],
                    background_hops=bg_hops,
                )
            )

    if len(runs) != int(sched["totalJudgedRuns"]):
        raise RuntimeError(
            f"Campaign run count {len(runs)} != SysML totalJudgedRuns {sched['totalJudgedRuns']}"
        )
    return tuple(runs)

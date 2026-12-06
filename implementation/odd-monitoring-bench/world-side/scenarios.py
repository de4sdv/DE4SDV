"""System 2 scenario catalog and deterministic Town06_Opt / offline stimulus drivers for INC-ODD-001.

Generates exact simulation-timestamped stimuli for all 21 judged runs across SC-ODD-001..SC-ODD-006
using exclusively the SysML-projected odd_bench_topology.json and highway_corridor.openodd.json
(zero hard-coded highway threshold duplicates).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SCENARIO_ID_BY_PREFIX: dict[str, tuple[str, str]] = {
    "sc_odd_001_": ("SC-ODD-001", "nominalHighwayDriving"),
    "sc_odd_002_": ("SC-ODD-002", "preActivationInhibition"),
    "sc_odd_003_": ("SC-ODD-003", "weatherOrIlluminationExit"),
    "sc_odd_004_": ("SC-ODD-004", "speedOrZoneBoundaryExit"),
    "sc_odd_005_": ("SC-ODD-005", "unavailableOrStaleObservations"),
    "sc_odd_006_": ("SC-ODD-006", "eligibilityRecoveryAfterExit"),
}


@dataclass(frozen=True)
class ScenarioRunPlan:
    run_key: str
    scenario_id: str
    scenario_enum: str
    active_fault_run: bool
    silence_fault_run: bool
    recovery_run: bool
    fault_start_s: float | None
    return_inside_bounds_s: float | None
    last_event_s: float
    duration_s: float
    description: str


def _scenario_identity(run_key: str) -> tuple[str, str]:
    for prefix, ident in SCENARIO_ID_BY_PREFIX.items():
        if run_key.startswith(prefix):
            return ident
    raise ValueError(f"Unknown INC-ODD-001 run key prefix: {run_key!r}")


def _weather_by_name(topology: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["presetName"]: p for p in topology["weatherPresets"]}


def build_21_run_plans(topology: dict[str, Any]) -> list[ScenarioRunPlan]:
    """Build deterministic metadata plans for all 21 SysML-scheduled runs."""
    run_keys: list[str] = list(topology["campaignSchedule"]["judgedRunKeys"])
    plans: list[ScenarioRunPlan] = []
    for key in run_keys:
        sc_id, sc_enum = _scenario_identity(key)
        if key == "sc_odd_001_nominal_clear_day":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, False, False, None, None, 3.5, 5.5,
                                         "Nominal clear-day highway engagement and cruise on road 40 lane -5."))
        elif key == "sc_odd_001_light_rain_boundary_warning":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, False, False, None, None, 3.5, 5.5,
                                         "Light-rain highway engagement inside boundaryWarning (s >= 420 m)."))
        elif key.startswith("sc_odd_002_"):
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, False, False, None, None, 3.5, 5.0,
                                         f"Pre-activation inhibition for attribute outside ODD ({key})."))
        elif key.startswith("sc_odd_003_"):
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, False, 5.0, None, 5.0, 6.5,
                                         f"Active highway weather/illumination exit ({key})."))
        elif key == "sc_odd_004_overspeed_exit":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, False, 5.0, None, 5.0, 6.5,
                                         "Active highway overspeed exit above projected ego speed ceiling."))
        elif key == "sc_odd_004_zone_boundary_exit":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, False, 5.5, None, 5.5, 7.0,
                                         "Active corridor traversal through boundaryWarning (4.5 s) onto road 71 (5.5 s)."))
        elif key == "sc_odd_005_preact_startup_warmup":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, False, False, None, None, 1.5, 4.5,
                                         "Pre-activation request during unknownFailClosed startup warm-up."))
        elif key == "sc_odd_005_preact_invalid_sample":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, False, False, None, None, 3.5, 5.0,
                                         "Pre-activation request while onboard COD observations are invalid."))
        elif key == "sc_odd_005_preact_stream_silence":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, False, True, False, 1.0, None, 2.0, 3.5,
                                         "Pre-activation request during observation stream silence > freshness ceiling."))
        elif key == "sc_odd_005_active_invalid_sample":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, False, 5.0, None, 5.0, 6.5,
                                         "Active highway driving interrupted by explicit invalid COD sample."))
        elif key == "sc_odd_005_active_stream_silence":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, True, False, 5.0, None, 5.3, 6.6,
                                         "Active highway driving interrupted by observation stream silence after 5.0 s."))
        elif key == "sc_odd_006_clean_recovery_and_manual_reengage":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, True, 5.0, 6.0, 10.0, 11.5,
                                         "Active exit at 5.0 s, return inside bounds at 6.0 s, recovery at 9.0 s, manual re-engage at 10.0 s."))
        elif key == "sc_odd_006_interrupted_recovery_timer_reset":
            plans.append(ScenarioRunPlan(key, sc_id, sc_enum, True, False, True, 5.0, 8.1, 12.0, 13.5,
                                         "Active exit at 5.0 s, return at 6.0 s interrupted at 8.0 s, clean recovery from 8.1 s -> 11.1 s, manual request at 12.0 s."))
        else:
            raise ValueError(f"Unhandled scheduled run key: {key!r}")
    return plans


def generate_stimulus_events(
    plan: ScenarioRunPlan,
    topology: dict[str, Any],
    openodd_doc: dict[str, Any],
) -> list[dict[str, Any]]:
    """Generate deterministic 100 ms COD cadence stimulus events for one scheduled run."""
    rs = openodd_doc["runtime_supervision"]
    cadence_s = rs["cod_cadence_ms"] / 1000.0
    geom = topology["corridorGeometry"]
    weather = _weather_by_name(topology)

    clear_w = weather["clear_day"]
    light_w = weather["light_rain"]
    heavy_w = weather["heavy_rain"]
    fog_w = weather["dense_fog"]
    night_w = weather["night_dark"]

    cruise_speed = geom["nominalCruiseSpeedKmh"]
    overspeed = geom["overspeedTargetKmh"]
    zone_exit_speed = geom["zoneExitCruiseSpeedKmh"]

    key = plan.run_key
    n_ticks = int(round(plan.duration_s / cadence_s)) + 1
    events: list[dict[str, Any]] = []

    for tick in range(n_ticks):
        t = round(tick * cadence_s, 6)

        # Default nominal in-ODD observations from projected geometry & weather presets.
        ob = {
            "kind": "onboard",
            "sim_time_s": t,
            "ego_speed_kmh": cruise_speed,
            "lane_marking_state": "clear",
            "perception_health": "valid",
            "sample_time_s": t,
            "sample_valid": True,
        }
        ex = {
            "kind": "external",
            "sim_time_s": t,
            "roadway_class": "motorway",
            "zone_status": "insideAuthorizedZone",
            "precipitation": clear_w["mappedPrecipitation"],
            "visibility_range_m": clear_w["mappedVisibilityMeters"],
            "illumination": clear_w["mappedIllumination"],
            "sample_time_s": t,
            "sample_valid": True,
        }
        emit_observations = True
        activation_at_tick = False

        if key == "sc_odd_001_nominal_clear_day":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_001_light_rain_boundary_warning":
            ex["precipitation"] = light_w["mappedPrecipitation"]
            ex["visibility_range_m"] = light_w["mappedVisibilityMeters"]
            ex["illumination"] = light_w["mappedIllumination"]
            if t >= 3.2 - 1e-6:
                ex["zone_status"] = "approachingZoneBoundary"
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_roadway_class":
            ex["roadway_class"] = "urbanStreet"
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_lane_markings":
            ob["lane_marking_state"] = "absent"
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_authorized_zone":
            ex["zone_status"] = "outsideAuthorizedZone"
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_precipitation":
            ex["precipitation"] = heavy_w["mappedPrecipitation"]
            ex["visibility_range_m"] = heavy_w["mappedVisibilityMeters"]
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_visibility":
            ex["precipitation"] = fog_w["mappedPrecipitation"]
            ex["visibility_range_m"] = fog_w["mappedVisibilityMeters"]
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_illumination":
            ex["illumination"] = night_w["mappedIllumination"]
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_002_ego_speed":
            ob["ego_speed_kmh"] = overspeed
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_003_heavy_rain_exit":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t >= 5.0 - 1e-6:
                ex["precipitation"] = heavy_w["mappedPrecipitation"]
                ex["visibility_range_m"] = heavy_w["mappedVisibilityMeters"]
        elif key == "sc_odd_003_dense_fog_exit":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t >= 5.0 - 1e-6:
                ex["visibility_range_m"] = fog_w["mappedVisibilityMeters"]
        elif key == "sc_odd_003_night_exit":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t >= 5.0 - 1e-6:
                ex["illumination"] = night_w["mappedIllumination"]
        elif key == "sc_odd_004_overspeed_exit":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t >= 5.0 - 1e-6:
                ob["ego_speed_kmh"] = overspeed
        elif key == "sc_odd_004_zone_boundary_exit":
            ob["ego_speed_kmh"] = zone_exit_speed
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if 4.5 - 1e-6 <= t < 5.5 - 1e-6:
                ex["zone_status"] = "approachingZoneBoundary"
            elif t >= 5.5 - 1e-6:
                ex["zone_status"] = "outsideAuthorizedZone"
        elif key == "sc_odd_005_preact_startup_warmup":
            activation_at_tick = (abs(t - 1.5) < 1e-6)
        elif key == "sc_odd_005_preact_invalid_sample":
            ob["sample_valid"] = False
            ob["perception_health"] = "unavailable"
            activation_at_tick = (abs(t - 3.5) < 1e-6)
        elif key == "sc_odd_005_preact_stream_silence":
            if t > 1.0 + 1e-6:
                emit_observations = False
            activation_at_tick = (abs(t - 2.0) < 1e-6)
        elif key == "sc_odd_005_active_invalid_sample":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t >= 5.0 - 1e-6:
                ob["sample_valid"] = False
                ob["perception_health"] = "unavailable"
        elif key == "sc_odd_005_active_stream_silence":
            activation_at_tick = (abs(t - 3.5) < 1e-6)
            if t > 5.0 + 1e-6:
                emit_observations = False
        elif key == "sc_odd_006_clean_recovery_and_manual_reengage":
            if 5.0 - 1e-6 <= t < 6.0 - 1e-6:
                ex["precipitation"] = heavy_w["mappedPrecipitation"]
                ex["visibility_range_m"] = heavy_w["mappedVisibilityMeters"]
            activation_at_tick = (abs(t - 3.5) < 1e-6) or (abs(t - 10.0) < 1e-6)
        elif key == "sc_odd_006_interrupted_recovery_timer_reset":
            if 5.0 - 1e-6 <= t < 6.0 - 1e-6:
                ex["visibility_range_m"] = fog_w["mappedVisibilityMeters"]
            elif abs(t - 8.0) < 1e-6:
                ob["sample_valid"] = False
                ob["perception_health"] = "unavailable"
            activation_at_tick = (abs(t - 3.5) < 1e-6) or (abs(t - 10.0) < 1e-6) or (abs(t - 12.0) < 1e-6)
        else:
            raise ValueError(f"No stimulus generator for {key!r}")

        if emit_observations:
            events.append(ob)
            events.append(ex)
        events.append({"kind": "tick", "sim_time_s": t})
        if activation_at_tick:
            events.append({"kind": "activation_request", "sim_time_s": t, "requested": True, "request_time_s": t})

    return events


def write_stimulus_jsonl(events: list[dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for ev in events:
            f.write(json.dumps(ev, sort_keys=True) + "\n")


def build_town06_live_scenario_plan(topology: dict[str, Any]) -> dict[str, Any]:
    """Produce live Town06_Opt CARLA 1.0 execution plan metadata (used in slice 10b-3 after owner spend Go)."""
    geom = topology["corridorGeometry"]
    return {
        "schema": "de4sdv.odd_town06_live_plan.v1",
        "map": topology["simulatorMap"],
        "simulator_pin": topology["simulatorVersionPin"],
        "vehicle_blueprint": topology["vehicleBlueprint"],
        "fixed_delta_seconds": topology["fixedDeltaSeconds"],
        "cod_stride_ticks": topology["codStrideTicks"],
        "corridor_geometry": geom,
        "weather_presets": topology["weatherPresets"],
        "runs": [
            {
                "run_key": p.run_key,
                "scenario_id": p.scenario_id,
                "scenario_enum": p.scenario_enum,
                "duration_s": p.duration_s,
                "description": p.description,
            }
            for p in build_21_run_plans(topology)
        ],
    }

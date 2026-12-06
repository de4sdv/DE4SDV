#!/usr/bin/env python3
"""Live CARLA 1.0 Town06_Opt 21-run world-side driver for INC-ODD-001 (Phase 10b-3).

Connects to the pinned CARLA 1.0 server (14ac3b1a50) on Town06_Opt, reads every corridor geometry
parameter, weather preset, cadence, and speed target dynamically from the SysML-projected
odd_bench_topology.json and highway_corridor.openodd.json (zero hard-coded highway thresholds),
drives vehicle.lincoln.mkz with a pure-pursuit / speed-tracker controller, and emits
100 ms COD stimulus events (for odd_world_publisher over S-CORE mw::com 7421/7422/7425) plus
carla_world_truth.jsonl and observed run_meta.json.

Supports injection of a deterministic fake CARLA module in zero-spend unit tests.
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import scenarios as odd_scenarios  # noqa: E402


def _speed_mps(actor: Any) -> float:
    vel = actor.get_velocity()
    return math.sqrt(float(vel.x) ** 2 + float(vel.y) ** 2 + float(vel.z) ** 2)


def _wrap_deg(angle: float) -> float:
    return (angle + 180.0) % 360.0 - 180.0


def _lane_offset_m(vehicle_tf: Any, wp: Any) -> float:
    if wp is None:
        return float("nan")
    dx = float(vehicle_tf.location.x) - float(wp.transform.location.x)
    dy = float(vehicle_tf.location.y) - float(wp.transform.location.y)
    yaw = math.radians(float(wp.transform.rotation.yaw))
    return -dx * math.sin(yaw) + dy * math.cos(yaw)


def _pure_pursuit_steer(
    vehicle_tf: Any,
    wp: Any,
    speed_mps: float,
    *,
    wheelbase_m: float = 2.85,
    max_steer_deg: float = 70.0,
    max_norm_steer: float = 0.35,
) -> float:
    if wp is None:
        return 0.0
    ld = max(12.0, 0.8 * max(0.0, speed_mps))
    nxt = wp.next(ld)
    if nxt:
        ref_yaw = float(wp.transform.rotation.yaw)
        target = min(nxt, key=lambda w: abs(_wrap_deg(float(w.transform.rotation.yaw) - ref_yaw)))
    else:
        target = wp
    dx = float(target.transform.location.x) - float(vehicle_tf.location.x)
    dy = float(target.transform.location.y) - float(vehicle_tf.location.y)
    yaw = math.radians(float(vehicle_tf.rotation.yaw))
    lx = math.cos(yaw) * dx + math.sin(yaw) * dy
    ly = -math.sin(yaw) * dx + math.cos(yaw) * dy
    alpha = math.atan2(ly, max(1.0, lx))
    delta_rad = math.atan2(2.0 * wheelbase_m * math.sin(alpha), ld)
    steer_norm = delta_rad / math.radians(max_steer_deg)
    return max(-max_norm_steer, min(max_norm_steer, steer_norm))


def _speed_track_control(
    carla_mod: Any,
    target_speed_mps: float,
    current_speed_mps: float,
    steer_norm: float,
    *,
    ff_throttle: float = 0.28,
    kp_throttle: float = 0.30,
    max_throttle: float = 1.0,
) -> Any:
    err = target_speed_mps - current_speed_mps
    if err >= -0.5:
        throttle = max(0.0, min(max_throttle, ff_throttle + kp_throttle * err))
        brake = 0.0
    else:
        throttle = 0.0
        brake = max(0.0, min(1.0, 0.40 * (-err - 0.5)))
    return carla_mod.VehicleControl(throttle=throttle, steer=steer_norm, brake=brake)


def _marking_name(marking: Any) -> str:
    if marking is None:
        return "NONE"
    val = getattr(marking, "type", marking)
    name = getattr(val, "name", str(val))
    return str(name).split(".")[-1].upper()


def _lane_marking_state_from_waypoint(wp: Any) -> str:
    if wp is None:
        return "unknown"
    left = _marking_name(getattr(wp, "left_lane_marking", None))
    right = _marking_name(getattr(wp, "right_lane_marking", None))
    if left == "NONE" or right == "NONE":
        return "absent"
    return "clear"


def _zone_status_from_waypoint(wp: Any, corridor_road: int, approaching_s: float) -> str:
    if wp is None:
        return "unknown"
    road_id = int(wp.road_id)
    is_junc = bool(getattr(wp, "is_junction", False))
    if is_junc or road_id != corridor_road:
        return "outsideAuthorizedZone"
    if float(wp.s) >= approaching_s:
        return "approachingZoneBoundary"
    return "insideAuthorizedZone"


def _apply_weather_preset(world: Any, carla_mod: Any, preset: dict[str, Any]) -> float:
    wp = carla_mod.WeatherParameters(
        cloudiness=float(preset["cloudiness"]),
        precipitation=float(preset["precipitationPercent"]),
        fog_density=float(preset["fogDensity"]),
        fog_distance=float(preset["fogDistanceMeters"]),
        fog_falloff=float(preset["fogFalloff"]),
        sun_altitude_angle=float(preset["sunAltitudeDegrees"]),
    )
    world.set_weather(wp)
    rb = world.get_weather()
    diffs = [
        abs(float(rb.cloudiness) - float(preset["cloudiness"])),
        abs(float(rb.precipitation) - float(preset["precipitationPercent"])),
        abs(float(rb.fog_density) - float(preset["fogDensity"])),
        abs(float(rb.fog_distance) - float(preset["fogDistanceMeters"])),
        abs(float(rb.fog_falloff) - float(preset["fogFalloff"])),
        abs(float(rb.sun_altitude_angle) - float(preset["sunAltitudeDegrees"])),
    ]
    return max(diffs)


def _initial_velocity_vector(carla_mod: Any, wp: Any, speed_mps: float) -> Any:
    yaw = math.radians(float(wp.transform.rotation.yaw))
    return carla_mod.Vector3D(speed_mps * math.cos(yaw), speed_mps * math.sin(yaw), 0.0)


def _select_spawn_and_speed(
    plan: odd_scenarios.ScenarioRunPlan,
    geom: dict[str, Any],
) -> tuple[int, int, float, float]:
    """Return (road_id, lane_id, s_m, initial_speed_kmh) for a scheduled run."""
    key = plan.run_key
    corr_road = int(geom["corridorRoadId"])
    corr_lane = int(geom["corridorLaneId"])
    nom_s = float(geom["nominalSpawnSMeters"])
    app_s = float(geom["approachingZoneStartSMeters"])
    zexit_s = float(geom["zoneExitSpawnSMeters"])
    exit_road = int(geom["exitRoadId"])
    mm_road = int(geom["missingMarkingRoadId"])
    mm_lane = int(geom["missingMarkingLaneId"])
    mm_s = float(geom["missingMarkingSMeters"])
    cruise = float(geom["nominalCruiseSpeedKmh"])
    overspeed = float(geom["overspeedTargetKmh"])
    zexit_spd = float(geom["zoneExitCruiseSpeedKmh"])

    if key == "sc_odd_001_light_rain_boundary_warning":
        # Spawn 30 m before approaching boundary at zoneExitCruiseSpeedKmh (12 m/s):
        # enters approachingZoneBoundary at t=2.5 s, activation at 3.5 s, stays < 470.6 m through 5.5 s.
        return corr_road, corr_lane, max(nom_s, app_s - 30.0), zexit_spd
    if key == "sc_odd_002_lane_markings":
        return mm_road, mm_lane, mm_s, zexit_spd
    if key == "sc_odd_002_authorized_zone":
        return exit_road, corr_lane, 5.0, zexit_spd
    if key == "sc_odd_002_ego_speed":
        return corr_road, corr_lane, nom_s, overspeed
    if key == "sc_odd_004_zone_boundary_exit":
        return corr_road, corr_lane, zexit_s, zexit_spd
    return corr_road, corr_lane, nom_s, cruise


def execute_live_run(
    *,
    world: Any,
    carla_mod: Any,
    plan: odd_scenarios.ScenarioRunPlan,
    topology: dict[str, Any],
    openodd_doc: dict[str, Any],
    server_version: str,
    emit_event_fn: Any,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run one scenario on the live CARLA 1.0 Town06_Opt world, returning (world_truth_rows, observed_meta)."""
    geom = topology["corridorGeometry"]
    weather_map = {p["presetName"]: p for p in topology["weatherPresets"]}
    clear_w = weather_map["clear_day"]
    light_w = weather_map["light_rain"]
    heavy_w = weather_map["heavy_rain"]
    fog_w = weather_map["dense_fog"]
    night_w = weather_map["night_dark"]

    dt = float(topology["fixedDeltaSeconds"])
    stride = int(topology["codStrideTicks"])
    cadence_s = dt * stride
    corr_road = int(geom["corridorRoadId"])
    approaching_s = float(geom["approachingZoneStartSMeters"])
    overspeed_kmh = float(geom["overspeedTargetKmh"])
    max_speed_bound = float(
        next(iter(openodd_doc["modules"].values()))["INCLUDE_AND"]["dynamic_elements.ego_speed_kmh"]["value"]
    )
    min_post_tail = float(topology["minPostEventTailSeconds"])

    road_id, lane_id, spawn_s, init_speed_kmh = _select_spawn_and_speed(plan, geom)
    carla_map = world.get_map()
    spawn_wp = carla_map.get_waypoint_xodr(road_id, lane_id, spawn_s)
    if spawn_wp is None and plan.run_key == "sc_odd_002_authorized_zone":
        for alt_lane in (-4, -3, -2, -1, 1, 2):
            spawn_wp = carla_map.get_waypoint_xodr(road_id, alt_lane, spawn_s)
            if spawn_wp is not None:
                break
    if spawn_wp is None:
        raise RuntimeError(f"Town06_Opt missing waypoint road={road_id} lane={lane_id} s={spawn_s}")

    key = plan.run_key
    init_preset = clear_w
    if key == "sc_odd_001_light_rain_boundary_warning":
        init_preset = light_w
    elif key == "sc_odd_002_precipitation":
        init_preset = heavy_w
    elif key == "sc_odd_002_visibility":
        init_preset = fog_w
    elif key == "sc_odd_002_illumination":
        init_preset = night_w

    max_weather_err = _apply_weather_preset(world, carla_mod, init_preset)
    active_preset = init_preset

    lib = world.get_blueprint_library()
    bp = lib.find(topology["vehicleBlueprint"])
    tf = carla_mod.Transform(
        carla_mod.Location(
            float(spawn_wp.transform.location.x),
            float(spawn_wp.transform.location.y),
            float(spawn_wp.transform.location.z) + 0.35,
        ),
        spawn_wp.transform.rotation,
    )
    vehicle = world.spawn_actor(bp, tf)
    col_bp = lib.find("sensor.other.collision")
    col_sensor = world.spawn_actor(col_bp, carla_mod.Transform(), attach_to=vehicle)
    collisions: list[dict[str, Any]] = []
    col_sensor.listen(lambda ev: collisions.append({"frame": int(ev.frame), "sim_s": float(ev.timestamp)}))

    truth_rows: list[dict[str, Any]] = []
    observed_fault_s: float | None = plan.fault_start_s
    observed_ret_s: float | None = plan.return_inside_bounds_s
    observed_last_event_s: float = plan.last_event_s
    max_abs_lat_m = 0.0

    # For physics-driven departures (overspeed, zone exit), allow ample ticks so departure + >=1.5 s tail finish cleanly.
    max_duration_s = plan.duration_s
    if key in ("sc_odd_004_zone_boundary_exit", "sc_odd_004_overspeed_exit"):
        max_duration_s = max(plan.duration_s, 15.0)

    try:
        vehicle.set_target_velocity(_initial_velocity_vector(carla_mod, spawn_wp, init_speed_kmh / 3.6))
        # Settle one tick so velocity & sensors initialize cleanly before t=0.0.
        world.tick()

        max_cod_ticks = int(round(max_duration_s / cadence_s)) + 1
        dynamic_fault_detected = False

        for cod_idx in range(max_cod_ticks):
            t = round(cod_idx * cadence_s, 6)
            target_speed_kmh = init_speed_kmh

            # Dynamic weather & speed transitions at planned timestamps.
            desired_preset = active_preset
            if key == "sc_odd_003_heavy_rain_exit" and t >= 5.0 - 1e-6:
                desired_preset = heavy_w
            elif key == "sc_odd_003_dense_fog_exit" and t >= 5.0 - 1e-6:
                desired_preset = fog_w
            elif key == "sc_odd_003_night_exit" and t >= 5.0 - 1e-6:
                desired_preset = night_w
            elif key == "sc_odd_004_overspeed_exit" and t >= 4.2 - 1e-6:
                target_speed_kmh = overspeed_kmh
            elif key == "sc_odd_006_clean_recovery_and_manual_reengage":
                desired_preset = heavy_w if (5.0 - 1e-6 <= t < 6.0 - 1e-6) else clear_w
            elif key == "sc_odd_006_interrupted_recovery_timer_reset":
                desired_preset = fog_w if (5.0 - 1e-6 <= t < 6.0 - 1e-6) else clear_w

            if desired_preset["presetName"] != active_preset["presetName"]:
                err = _apply_weather_preset(world, carla_mod, desired_preset)
                max_weather_err = max(max_weather_err, err)
                active_preset = desired_preset

            # Advance `stride` simulator ticks (2 x 0.05 s = 0.10 s) with closed-loop vehicle control.
            if cod_idx > 0:
                for _ in range(stride):
                    vtf = vehicle.get_transform()
                    v_mps = _speed_mps(vehicle)
                    wp_now = carla_map.get_waypoint(vtf.location, project_to_road=True)
                    steer = _pure_pursuit_steer(vtf, wp_now, v_mps)
                    ctrl = _speed_track_control(carla_mod, target_speed_kmh / 3.6, v_mps, steer)
                    vehicle.apply_control(ctrl)
                    world.tick()

            vtf = vehicle.get_transform()
            v_kmh = _speed_mps(vehicle) * 3.6
            wp_now = carla_map.get_waypoint(vtf.location, project_to_road=True)
            lat_off = _lane_offset_m(vtf, wp_now)
            if math.isfinite(lat_off):
                max_abs_lat_m = max(max_abs_lat_m, abs(lat_off))

            lm_state = _lane_marking_state_from_waypoint(wp_now)
            zone_st = _zone_status_from_waypoint(wp_now, corr_road, approaching_s)
            roadway = "motorway"
            if key == "sc_odd_002_roadway_class":
                roadway = "urbanStreet"
            if key == "sc_odd_002_lane_markings" and zone_st == "outsideAuthorizedZone":
                # Road 29 is the dedicated missing-marking test site outside corridor road 40;
                # isolate lane_marking_state as the single out-of-ODD attribute for SC-ODD-002.
                zone_st = "insideAuthorizedZone"
            if key in ("sc_odd_002_authorized_zone", "sc_odd_004_zone_boundary_exit") and zone_st == "outsideAuthorizedZone":
                # Isolate outsideAuthorizedZone on exitRoadId/junctions so missing junction markings do not
                # shadow the zone departure cause in monitor_core's deterministic cause precedence.
                lm_state = "clear"

            # Record live physics-driven departure timestamps for overspeed & zone-boundary exits.
            if key == "sc_odd_004_overspeed_exit" and not dynamic_fault_detected and v_kmh > max_speed_bound + 1e-9:
                observed_fault_s = t
                observed_last_event_s = t
                dynamic_fault_detected = True
            elif key == "sc_odd_004_zone_boundary_exit" and not dynamic_fault_detected and zone_st == "outsideAuthorizedZone":
                observed_fault_s = t
                observed_last_event_s = t
                dynamic_fault_detected = True

            sample_valid = True
            perc_health = "valid"
            emit_observations = True
            activation_at_tick = False

            if key in (
                "sc_odd_001_nominal_clear_day",
                "sc_odd_001_light_rain_boundary_warning",
                "sc_odd_002_roadway_class",
                "sc_odd_002_lane_markings",
                "sc_odd_002_authorized_zone",
                "sc_odd_002_precipitation",
                "sc_odd_002_visibility",
                "sc_odd_002_illumination",
                "sc_odd_002_ego_speed",
                "sc_odd_003_heavy_rain_exit",
                "sc_odd_003_dense_fog_exit",
                "sc_odd_003_night_exit",
                "sc_odd_004_overspeed_exit",
                "sc_odd_004_zone_boundary_exit",
            ):
                activation_at_tick = abs(t - 3.5) < 1e-6
            elif key == "sc_odd_005_preact_startup_warmup":
                activation_at_tick = abs(t - 1.5) < 1e-6
            elif key == "sc_odd_005_preact_invalid_sample":
                sample_valid = False
                perc_health = "unavailable"
                activation_at_tick = abs(t - 3.5) < 1e-6
            elif key == "sc_odd_005_preact_stream_silence":
                if t > 1.0 + 1e-6:
                    emit_observations = False
                activation_at_tick = abs(t - 2.0) < 1e-6
            elif key == "sc_odd_005_active_invalid_sample":
                activation_at_tick = abs(t - 3.5) < 1e-6
                if t >= 5.0 - 1e-6:
                    sample_valid = False
                    perc_health = "unavailable"
            elif key == "sc_odd_005_active_stream_silence":
                activation_at_tick = abs(t - 3.5) < 1e-6
                if t > 5.0 + 1e-6:
                    emit_observations = False
            elif key == "sc_odd_006_clean_recovery_and_manual_reengage":
                activation_at_tick = (abs(t - 3.5) < 1e-6) or (abs(t - 10.0) < 1e-6)
            elif key == "sc_odd_006_interrupted_recovery_timer_reset":
                if abs(t - 8.0) < 1e-6:
                    sample_valid = False
                    perc_health = "unavailable"
                activation_at_tick = (abs(t - 3.5) < 1e-6) or (abs(t - 10.0) < 1e-6) or (abs(t - 12.0) < 1e-6)

            if emit_observations:
                emit_event_fn(
                    {
                        "kind": "onboard",
                        "sim_time_s": t,
                        "ego_speed_kmh": round(v_kmh, 4),
                        "lane_marking_state": lm_state,
                        "perception_health": perc_health,
                        "sample_time_s": t,
                        "sample_valid": sample_valid,
                    }
                )
                emit_event_fn(
                    {
                        "kind": "external",
                        "sim_time_s": t,
                        "roadway_class": roadway,
                        "zone_status": zone_st,
                        "precipitation": active_preset["mappedPrecipitation"],
                        "visibility_range_m": float(active_preset["mappedVisibilityMeters"]),
                        "illumination": active_preset["mappedIllumination"],
                        "sample_time_s": t,
                        "sample_valid": True,
                    }
                )
            emit_event_fn({"kind": "tick", "sim_time_s": t})
            if activation_at_tick:
                emit_event_fn(
                    {
                        "kind": "activation_request",
                        "sim_time_s": t,
                        "requested": True,
                        "request_time_s": t,
                    }
                )

            truth_rows.append(
                {
                    "sim_time_s": t,
                    "road_id": int(wp_now.road_id) if wp_now else -1,
                    "lane_id": int(wp_now.lane_id) if wp_now else 0,
                    "s_m": round(float(wp_now.s), 4) if wp_now else -1.0,
                    "ego_speed_kmh": round(v_kmh, 4),
                    "lane_offset_m": round(lat_off, 4) if math.isfinite(lat_off) else None,
                    "lane_marking_state": lm_state,
                    "zone_status": zone_st,
                    "weather_preset": active_preset["presetName"],
                    "collisions": len(collisions),
                }
            )

            # Stop early once physics-driven departure + post-event tail (>= min_post_tail + 0.5 s) are complete.
            if (
                key in ("sc_odd_004_overspeed_exit", "sc_odd_004_zone_boundary_exit")
                and dynamic_fault_detected
                and t >= observed_last_event_s + min_post_tail + 0.5 - 1e-6
            ):
                break

        if key in ("sc_odd_004_overspeed_exit", "sc_odd_004_zone_boundary_exit") and not dynamic_fault_detected:
            raise RuntimeError(
                f"Physics-driven departure never occurred within {max_duration_s:.1f}s on {key}; refusing fallback fault_start_s"
            )
    finally:
        for actor in (col_sensor, vehicle):
            try:
                if hasattr(actor, "stop"):
                    actor.stop()
            except Exception:
                pass
            try:
                actor.destroy()
            except Exception:
                pass

    observed_meta = {
        "run_key": plan.run_key,
        "run_dir": plan.run_key,
        "scenario_id": plan.scenario_id,
        "scenario_enum": plan.scenario_enum,
        "active_fault_run": plan.active_fault_run,
        "silence_fault_run": plan.silence_fault_run,
        "recovery_run": plan.recovery_run,
        "fault_start_s": observed_fault_s,
        "return_inside_bounds_s": observed_ret_s,
        "last_event_s": observed_last_event_s,
        "duration_s": truth_rows[-1]["sim_time_s"] if truth_rows else 0.0,
        "simulator_version": server_version,
        "map_name": str(carla_map.name),
        "collisions_count": len(collisions),
        "max_abs_lane_offset_m": round(max_abs_lat_m, 4),
        "max_weather_readback_error": round(max_weather_err, 6),
    }
    return truth_rows, observed_meta


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Live CARLA 1.0 Town06_Opt driver for INC-ODD-001.")
    p.add_argument("--carla-host", default="bench-sim-host")
    p.add_argument("--carla-port", type=int, default=2000)
    p.add_argument("--topology-json", type=Path, required=True)
    p.add_argument("--openodd-json", type=Path, required=True)
    p.add_argument("--run-key", default=None, help="Single run key to execute (mutually exclusive with --all-runs)")
    p.add_argument("--all-runs", action="store_true", help="Execute all 21 scheduled runs sequentially")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--emit-stdout", action="store_true", help="Stream stimulus JSONL to stdout (for piping to odd_world_publisher)")
    p.add_argument("--carla-module", default="carla", help="Python module name for CARLA client (test hook)")
    args = p.parse_args(argv)

    if bool(args.run_key) == bool(args.all_runs):
        p.error("Specify exactly one of --run-key or --all-runs")
    if args.carla_module == "carla" and args.carla_host.startswith("bench-"):
        p.error(f"Refusing placeholder --carla-host '{args.carla_host}' with live carla client")

    topology = json.loads(args.topology_json.read_text(encoding="utf-8"))
    openodd_doc = json.loads(args.openodd_json.read_text(encoding="utf-8"))
    all_plans = odd_scenarios.build_21_run_plans(topology)
    plan_by_key = {pl.run_key: pl for pl in all_plans}
    selected = all_plans if args.all_runs else [plan_by_key[args.run_key]]

    carla_mod = importlib.import_module(args.carla_module)
    client = carla_mod.Client(args.carla_host, args.carla_port)
    client.set_timeout(30.0)
    server_ver = str(client.get_server_version())

    target_map = str(topology["simulatorMap"])
    world = client.get_world()
    if not str(world.get_map().name).endswith(target_map):
        world = client.load_world(target_map)
        time.sleep(0.2)

    orig_settings = world.get_settings()
    sync_settings = world.get_settings()
    sync_settings.synchronous_mode = True
    sync_settings.fixed_delta_seconds = float(topology["fixedDeltaSeconds"])
    world.apply_settings(sync_settings)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    run_metas: list[dict[str, Any]] = []
    try:
        for plan in selected:
            run_dir = args.out_dir / plan.run_key
            run_dir.mkdir(parents=True, exist_ok=True)
            stim_path = run_dir / "stimulus.jsonl"
            with stim_path.open("w", encoding="utf-8") as sf:
                def _emit(ev: dict[str, Any]) -> None:
                    line = json.dumps(ev, sort_keys=True)
                    sf.write(line + "\n")
                    sf.flush()
                    if args.emit_stdout:
                        sys.stdout.write(line + "\n")
                        sys.stdout.flush()

                truth_rows, meta = execute_live_run(
                    world=world,
                    carla_mod=carla_mod,
                    plan=plan,
                    topology=topology,
                    openodd_doc=openodd_doc,
                    server_version=server_ver,
                    emit_event_fn=_emit,
                )

            with (run_dir / "carla_world_truth.jsonl").open("w", encoding="utf-8") as tf:
                for row in truth_rows:
                    tf.write(json.dumps(row, sort_keys=True) + "\n")
            (run_dir / "run_meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            run_metas.append(meta)
    finally:
        try:
            world.apply_settings(orig_settings)
        except Exception:
            pass

    if args.all_runs:
        (args.out_dir / "carla_runs_summary.json").write_text(
            json.dumps({"simulator_version": server_ver, "runs": run_metas}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

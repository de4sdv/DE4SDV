"""Tests live CARLA 1.0 Town06_Opt driver against a deterministic fake Town06_Opt physics world."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(BENCH / "runner")):
    if p not in sys.path:
        sys.path.insert(0, p)

from run_offline_rehearsal import compile_cpp20_binary  # noqa: E402
from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402
from world_side_import import load_evaluator_module  # noqa: E402


FAKE_CARLA_SOURCE = '''
from __future__ import annotations
import math

class Location:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

class Vector3D:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

class Rotation:
    def __init__(self, pitch=0.0, yaw=0.0, roll=0.0):
        self.pitch, self.yaw, self.roll = float(pitch), float(yaw), float(roll)
    def get_forward_vector(self):
        rad = math.radians(self.yaw)
        return Vector3D(math.cos(rad), math.sin(rad), 0.0)
    def get_right_vector(self):
        rad = math.radians(self.yaw)
        return Vector3D(-math.sin(rad), math.cos(rad), 0.0)

class Transform:
    def __init__(self, location=None, rotation=None):
        self.location = location or Location()
        self.rotation = rotation or Rotation()

class VehicleControl:
    def __init__(self, throttle=0.0, steer=0.0, brake=0.0):
        self.throttle = float(throttle)
        self.steer = float(steer)
        self.brake = float(brake)

class WeatherParameters:
    def __init__(self, **kw):
        self.cloudiness = float(kw.get("cloudiness", 0.0))
        self.precipitation = float(kw.get("precipitation", 0.0))
        self.precipitation_deposits = float(kw.get("precipitation_deposits", 0.0))
        self.fog_density = float(kw.get("fog_density", 0.0))
        self.fog_distance = float(kw.get("fog_distance", 100.0))
        self.fog_falloff = float(kw.get("fog_falloff", 0.0))
        self.sun_altitude_angle = float(kw.get("sun_altitude_angle", 45.0))
        self.wetness = float(kw.get("wetness", 0.0))

class _Marking:
    def __init__(self, name):
        self.type = name

class _Waypoint:
    def __init__(self, road_id, lane_id, s, x, y, left_type="Broken", right_type="Solid"):
        self.road_id = int(road_id)
        self.lane_id = int(lane_id)
        self.s = float(s)
        self.transform = Transform(Location(x, y, 0.0), Rotation(0.0, 0.0, 0.0))
        self.left_lane_marking = _Marking(left_type)
        self.right_lane_marking = _Marking(right_type)
    def next(self, dist):
        ns = self.s + float(dist)
        if self.road_id == 40 and ns >= 470.6:
            return [_Waypoint(71, self.lane_id, ns - 470.6, ns, self.transform.location.y)]
        return [_Waypoint(self.road_id, self.lane_id, ns, self.transform.location.x + float(dist), self.transform.location.y, self.left_lane_marking.type, self.right_lane_marking.type)]

class _Map:
    name = "Carla/Maps/Town06_Opt"
    def get_waypoint_xodr(self, road_id, lane_id, s):
        if int(road_id) == 29:
            return _Waypoint(29, lane_id, s, 1000.0 + float(s), 50.0, "NONE", "NONE")
        if int(road_id) == 40:
            return _Waypoint(40, lane_id, s, float(s), 0.0, "Broken", "Solid")
        if int(road_id) == 71:
            return _Waypoint(71, lane_id, s, 470.6 + float(s), 0.0, "NONE", "NONE")
        return _Waypoint(road_id, lane_id, s, float(s), 0.0, "Broken", "Solid")
    def get_waypoint(self, location, project_to_road=True):
        if location.y > 25.0:
            s = max(0.0, location.x - 1000.0)
            return _Waypoint(29, -6, s, 1000.0 + s, 50.0, "NONE", "NONE")
        if location.x >= 470.6:
            return _Waypoint(71, -5, location.x - 470.6, location.x, 0.0, "NONE", "NONE")
        return _Waypoint(40, -5, max(0.0, location.x), location.x, 0.0, "Broken", "Solid")

class _BlueprintLibrary:
    def find(self, name):
        return {"id": name}

class _Settings:
    def __init__(self):
        self.synchronous_mode = False
        self.fixed_delta_seconds = None

class _Sensor:
    def listen(self, cb):
        self._cb = cb
    def stop(self):
        pass
    def destroy(self):
        pass

class _Vehicle:
    def __init__(self, transform):
        self._tf = Transform(Location(transform.location.x, transform.location.y, transform.location.z), Rotation(transform.rotation.pitch, transform.rotation.yaw, transform.rotation.roll))
        self._vel = Vector3D(0.0, 0.0, 0.0)
        self._ctrl = VehicleControl()
    def set_target_velocity(self, v):
        self._vel = Vector3D(v.x, v.y, v.z)
    def apply_control(self, ctrl):
        self._ctrl = ctrl
    def get_transform(self):
        return self._tf
    def get_velocity(self):
        return self._vel
    def step(self, dt):
        speed = math.hypot(self._vel.x, self._vel.y)
        accel = 4.8 * self._ctrl.throttle - 7.5 * self._ctrl.brake
        speed = max(0.0, speed + accel * dt)
        self._vel = Vector3D(speed, 0.0, 0.0)
        self._tf.location.x += speed * dt
    def destroy(self):
        pass

class _World:
    def __init__(self):
        self._map = _Map()
        self._settings = _Settings()
        self._weather = WeatherParameters()
        self._vehicles = []
        self._frame = 0
    def get_map(self):
        return self._map
    def get_settings(self):
        s = _Settings()
        s.synchronous_mode = self._settings.synchronous_mode
        s.fixed_delta_seconds = self._settings.fixed_delta_seconds
        return s
    def apply_settings(self, s):
        self._settings = s
    def set_weather(self, w):
        self._weather = w
    def get_weather(self):
        return self._weather
    def get_blueprint_library(self):
        return _BlueprintLibrary()
    def spawn_actor(self, bp, tf, attach_to=None):
        if bp["id"] == "sensor.other.collision":
            return _Sensor()
        v = _Vehicle(tf)
        self._vehicles.append(v)
        return v
    def tick(self):
        dt = self._settings.fixed_delta_seconds or 0.05
        for v in self._vehicles:
            v.step(dt)
        self._frame += 1
        return self._frame

class Client:
    def __init__(self, host, port):
        self._world = _World()
    def set_timeout(self, t):
        pass
    def get_server_version(self):
        return "1.0.0-fake-town06"
    def get_world(self):
        return self._world
    def load_world(self, name):
        return self._world
'''


def test_carla_town06_driver_all_21_runs_close_loop_through_cpp20_monitor_and_pass_13_of_13_vcs(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    topo_path = Path(proj["runtime_dir"]) / "odd_bench_topology.json"
    openodd_path = Path(proj["openodd_path"])

    fake_mod_dir = tmp_path / "fake_mod"
    fake_mod_dir.mkdir()
    (fake_mod_dir / "fake_carla_town06.py").write_text(FAKE_CARLA_SOURCE, encoding="utf-8")

    runs_dir = tmp_path / "live_runs"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(fake_mod_dir) + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            str(BENCH / "world-side" / "carla_town06_driver.py"),
            "--carla-host",
            "127.0.0.1",
            "--carla-port",
            "2000",
            "--topology-json",
            str(topo_path),
            "--openodd-json",
            str(openodd_path),
            "--all-runs",
            "--out-dir",
            str(runs_dir),
            "--carla-module",
            "fake_carla_town06",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr

    summary = json.loads((runs_dir / "carla_runs_summary.json").read_text(encoding="utf-8"))
    assert len(summary["runs"]) == 21
    by_key = {r["run_key"]: r for r in summary["runs"]}

    # Verify zero collisions, exact weather readback, tight lane keeping, and physics-observed departure timestamps.
    for r in summary["runs"]:
        assert r["collisions_count"] == 0, r
        assert r["max_weather_readback_error"] == 0.0, r
        assert r["max_abs_lane_offset_m"] <= 0.25, r

    assert by_key["sc_odd_004_overspeed_exit"]["fault_start_s"] > 4.2
    assert by_key["sc_odd_004_zone_boundary_exit"]["fault_start_s"] > 3.5

    # Feed all 21 live-generated stimulus.jsonl files into the compiled C++20 monitor and evaluate all 13 VCs.
    inc_monitor = [BENCH / "contracts" / "include", BENCH / "monitor" / "include"]
    driver_bin = compile_cpp20_binary(
        BENCH / "monitor" / "src" / "odd_monitor_offline_driver.cpp",
        tmp_path / "odd_monitor_offline_driver",
        inc_monitor,
    )
    topo = json.loads(topo_path.read_text(encoding="utf-8"))
    manifest_runs = []
    for r in summary["runs"]:
        key = r["run_key"]
        rdir = runs_dir / key
        res = subprocess.run(
            [
                str(driver_bin),
                "--openodd-json",
                str(openodd_path),
                "--stimulus-jsonl",
                str(rdir / "stimulus.jsonl"),
                "--out-dir",
                str(rdir),
                "--run-identity",
                f"fake-live-{key}",
                "--scenario-id",
                str(r["scenario_id"]),
                "--build-commit",
                "fake-live-commit",
            ],
            capture_output=True,
            text=True,
        )
        assert res.returncode == 0, f"{key}: {res.stdout}\n{res.stderr}"
        m = dict(r)
        m["run_dir"] = key
        manifest_runs.append(m)

    manifest = {
        "schema": "de4sdv.odd_campaign_manifest.v1",
        "evidence_tier": "fake_carla_town06_unit_test_not_phase10_evidence",
        "configurationIdentity": topo["configurationId"],
        "receiptSha256": topo["receiptSha256"],
        "openoddSha256": proj["openodd_sha256"],
        "runs": manifest_runs,
    }
    manifest_path = runs_dir / "campaign_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    evaluators = load_evaluator_module(BENCH)
    openodd_doc = json.loads(openodd_path.read_text(encoding="utf-8"))
    insp = evaluators.inspect_monitor_realization_static(ROOT, topo)
    report = evaluators.evaluate_campaign(
        campaign_dir=runs_dir,
        topology=topo,
        openodd_doc=openodd_doc,
        expected_openodd_sha256=str(proj["openodd_sha256"]),
        inspection=insp,
    )
    failing = [c for c in report["cases"] if c["verdict"] != "pass"]
    assert report["verdictCounts"] == {"pass": 13, "fail": 0, "inconclusive": 0, "error": 0}, json.dumps(failing, indent=2)
    assert len(report["cases"]) == 13


def test_carla_town06_driver_refuses_placeholder_host_with_live_carla(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            str(BENCH / "world-side" / "carla_town06_driver.py"),
            "--topology-json",
            str(Path(proj["runtime_dir"]) / "odd_bench_topology.json"),
            "--openodd-json",
            str(proj["openodd_path"]),
            "--run-key",
            "sc_odd_001_nominal_clear_day",
            "--out-dir",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "placeholder" in (proc.stderr + proc.stdout).lower()

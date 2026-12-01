"""Tests for bench-only live VisionPilot scene tap -> someip_feeder NDJSON bridge."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest

SESSION_ROOT = Path(__file__).resolve().parent.parent
if str(SESSION_ROOT) not in sys.path:
    sys.path.insert(0, str(SESSION_ROOT))

import live_scene_bridge as bridge  # noqa: E402
import timeline as tl  # noqa: E402


def test_converts_live_pass_with_homography_boxes_speed_and_warning_transitions() -> None:
    # Simple identity-like homography mapping pixel (cx, bottom_y) -> (ahead = cx/10, left = bottom_y/100)
    h = [
        [0.1, 0.0, 0.0],
        [0.0, 0.01, 0.0],
        [0.0, 0.0, 1.0],
    ]
    passes = [
        {
            "sim_time_s": 1.0,
            "ego_speed_mps": 15.0,
            "warning_requested": False,
            "lane_points": [[10.0, 1.75], [20.0, 1.75]],
            "path_points": [[5.0, 0.0], [25.0, 0.0]],
            "boxes": [{"cx": 300.0, "bottom_y": 50.0, "level": 1}],
            "cipo_distance_m": 30.0,
            "cipo_velocity_ms": -6.0,
            "H_resized": h,
        },
        {
            "sim_time_s": 1.1,
            "ego_speed_mps": 14.0,
            "warning_requested": False,  # duplicate suppressed
            "lane_points": [[10.0, 1.75]],
            "path_points": [[5.0, 0.0]],
            "objects": [{"ahead": 28.0, "left": 0.2, "level": 1}],
            "cipo_distance_m": 150.0,  # at limit -> no acted-on object
            "cipo_velocity_ms": 0.0,
        },
        {
            "sim_time_s": 1.2,
            "ego_speed_mps": 12.0,
            "warning_requested": True,  # rising edge emitted
            "lane_points": [[10.0, 1.75]],
            "path_points": [[5.0, 0.0]],
            "objects": [{"ahead": 18.0, "left": 0.0, "level": 1}],
            "cipo_distance_m": 18.0,
            "cipo_velocity_ms": -9.0,
        },
    ]

    buf = io.StringIO()
    count = bridge.stream_lines((json.dumps(p) for p in passes), buf)
    lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
    assert count == len(lines)

    # Every emitted line must parse cleanly through timeline.parse_stream_record!
    seq = 1
    parsed = []
    for ln in lines:
        ev, seq = tl.parse_stream_record(ln, seq)
        parsed.append(ev)

    kinds = [e.kind for e in parsed]
    assert kinds.count("scene") == 3
    assert kinds.count("vehicle_speed") == 3
    assert kinds.count("collision_warning") == 2  # False, then True

    scenes = [e for e in parsed if e.kind == "scene"]
    assert scenes[0].payload["has_acted_on"] == 1
    assert scenes[0].payload["object_ahead_m"] == [30.0]
    assert scenes[0].payload["object_left_m"] == [0.5]
    assert scenes[1].payload["has_acted_on"] == 0
    assert scenes[2].payload["has_acted_on"] == 1

    speeds = [e.payload["speed_kmh"] for e in parsed if e.kind == "vehicle_speed"]
    assert speeds == [54.0, 50.4, 43.2]


def test_rejects_negative_sim_time_and_missing_homography_for_boxes() -> None:
    with pytest.raises(bridge.LiveTapError, match="sim_time_s"):
        bridge.convert_tap_pass_to_stream_records({"sim_time_s": -1.0})
    with pytest.raises(bridge.LiveTapError, match="homography"):
        bridge.convert_tap_pass_to_stream_records({"sim_time_s": 0.5, "boxes": [{"cx": 10, "bottom_y": 10, "level": 1}]})

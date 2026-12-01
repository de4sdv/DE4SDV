#!/usr/bin/env python3
"""Bench-only live VisionPilot scene + S-CORE telemetry bridge for INC-HMI-001 Path B.

Reads live per-pass observation NDJSON records emitted by VisionPilot's background worker
thread (same data VisionPilot logs to Rerun, without altering any driving algorithm) plus
live `score_interface.jsonl` telemetry (`in.vehicle_speed`, `out.warning_request`), applies
the exact candidate projection & bounds of `scene-replay/translate_frames.py`, and writes
normalized NDJSON records ready for `someip_feeder.py --stream-stdin`.

Explicit scope note: this bridge is bench-only instrumentation for simultaneous live Path B
sessions (CARLA + VisionPilot/S-CORE + AAOS IVI/HAR). It does not change the candidate's
driving behavior and never uses simulator ground truth.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Iterable, TextIO

HERE = Path(__file__).resolve().parent
BENCH_ROOT = HERE.parent
SCENE_REPLAY_DIR = BENCH_ROOT / "scene-replay"
SCENE_FORM_DIR = BENCH_ROOT / "scene-form"
SCENE_CODEC_DIR = BENCH_ROOT / "scene-contract" / "codec"

for _p in (str(SCENE_REPLAY_DIR), str(SCENE_FORM_DIR), str(SCENE_CODEC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scene_someip  # noqa: E402

ACTED_ON_LIMIT_M = 150.0
PANEL_AHEAD_MIN_M = -2.0
PANEL_AHEAD_MAX_M = 158.0
PANEL_LEFT_LIMIT_M = 60.0
MPS_TO_KMH = 3.6
FLT_EPSILON = 1.1920928955078125e-07


class LiveTapError(ValueError):
    """Raised on invalid live observation tap payloads."""


def project_box_bottom_center(
    h_resized: list[list[float]],
    cx: float,
    bottom_y: float,
) -> tuple[float, float] | None:
    """Apply VisionPilot's 3x3 homography `H_resized` to an image bottom-center point -> (ahead, left) in metres."""
    if len(h_resized) != 3 or any(len(row) != 3 for row in h_resized):
        raise LiveTapError("H_resized must be 3x3")
    w = h_resized[2][0] * cx + h_resized[2][1] * bottom_y + h_resized[2][2]
    if not math.isfinite(w) or abs(w) <= FLT_EPSILON:
        return None
    x_m = (h_resized[0][0] * cx + h_resized[0][1] * bottom_y + h_resized[0][2]) / w
    y_m = (h_resized[1][0] * cx + h_resized[1][1] * bottom_y + h_resized[1][2]) / w
    if not (math.isfinite(x_m) and math.isfinite(y_m)):
        return None
    # VisionPilot BEV frame: +x ahead, +y left.
    if not (PANEL_AHEAD_MIN_M <= x_m <= PANEL_AHEAD_MAX_M and abs(y_m) <= PANEL_LEFT_LIMIT_M):
        return None
    return float(x_m), float(y_m)


def convert_tap_pass_to_stream_records(
    raw_pass: dict[str, Any],
    *,
    h_resized_fallback: list[list[float]] | None = None,
    last_warning: bool | None = None,
) -> tuple[list[dict[str, Any]], bool | None]:
    """Convert one live VisionPilot observation tap object into `someip_feeder.py --stream-stdin` records.

    Expected keys in `raw_pass`:
      - `sim_time_s`: float >= 0
      - `lane_points`: list of `[ahead, left]` (already in metres, optional -> [])
      - `path_points`: list of `[ahead, left]` (already in metres, optional -> [])
      - `objects`: list of `{"ahead": float, "left": float, "level": int}` OR
        `boxes`: list of `{"cx": float, "bottom_y": float, "level": int}` projected via `H_resized`
      - `cipo_distance_m`: optional float (acted-on iff finite and 0 <= d < 150.0)
      - `cipo_velocity_ms`: optional float (required when acted-on)
      - `ego_speed_mps`: optional float >= 0 -> emits `vehicle_speed` (km/h)
      - `warning_requested`: optional bool -> emits `collision_warning` on state change
    """
    sim_s = raw_pass.get("sim_time_s")
    if isinstance(sim_s, bool) or not isinstance(sim_s, (int, float)) or not math.isfinite(sim_s) or sim_s < 0.0:
        raise LiveTapError(f"invalid sim_time_s: {sim_s!r}")
    sim_s = float(sim_s)

    out: list[dict[str, Any]] = []

    ego_mps = raw_pass.get("ego_speed_mps")
    if ego_mps is not None:
        if isinstance(ego_mps, bool) or not isinstance(ego_mps, (int, float)) or not math.isfinite(ego_mps):
            raise LiveTapError(f"invalid ego_speed_mps: {ego_mps!r}")
        out.append({"kind": "vehicle_speed", "sim_time_s": sim_s, "speed_kmh": max(0.0, float(ego_mps) * MPS_TO_KMH)})

    warn = raw_pass.get("warning_requested")
    new_warning = last_warning
    if isinstance(warn, bool):
        if last_warning is None or warn != last_warning:
            new_warning = warn
            out.append({"kind": "collision_warning", "sim_time_s": sim_s, "alert": warn})

    lane_pts = [
        {"ahead": float(pt[0]), "left": float(pt[1])}
        for pt in raw_pass.get("lane_points", [])
    ][: scene_someip.LANE_POINTS_MAX]

    path_pts = [
        {"ahead": float(pt[0]), "left": float(pt[1])}
        for pt in raw_pass.get("path_points", [])
    ][: scene_someip.PATH_POINTS_MAX]

    scene_objs: list[dict[str, Any]] = []
    if "objects" in raw_pass:
        for obj in raw_pass["objects"]:
            a, l = float(obj["ahead"]), float(obj["left"])
            if PANEL_AHEAD_MIN_M <= a <= PANEL_AHEAD_MAX_M and abs(l) <= PANEL_LEFT_LIMIT_M:
                scene_objs.append({"objectPosition": {"ahead": a, "left": l}, "level": int(obj["level"])})
    elif raw_pass.get("boxes"):
        h = raw_pass.get("H_resized") or h_resized_fallback
        if h is None:
            raise LiveTapError("boxes provided without H_resized or fallback homography")
        for box in raw_pass["boxes"]:
            proj = project_box_bottom_center(h, float(box["cx"]), float(box["bottom_y"]))
            if proj is not None:
                scene_objs.append({"objectPosition": {"ahead": proj[0], "left": proj[1]}, "level": int(box["level"])})
    scene_objs = scene_objs[: scene_someip.SCENE_OBJECTS_MAX]

    msg: dict[str, Any] = {
        "captureTime": sim_s,
        "lanePoints": lane_pts,
        "pathPoints": path_pts,
        "sceneObjects": scene_objs,
    }
    cipo_d = raw_pass.get("cipo_distance_m")
    cipo_v = raw_pass.get("cipo_velocity_ms")
    if (
        cipo_d is not None
        and cipo_v is not None
        and not isinstance(cipo_d, bool)
        and not isinstance(cipo_v, bool)
        and math.isfinite(float(cipo_d))
        and math.isfinite(float(cipo_v))
        and 0.0 <= float(cipo_d) < ACTED_ON_LIMIT_M
    ):
        msg["actedOnObjectDistance"] = float(cipo_d)
        msg["actedOnObjectSpeed"] = float(cipo_v)

    # Validate via scene_someip before emitting.
    scene_someip.scene_form_message_to_fields(msg, sequence=1)
    out.append({"kind": "scene", "message": msg})
    return out, new_warning


def stream_lines(
    lines: Iterable[str],
    out_stream: TextIO,
    *,
    h_resized_fallback: list[list[float]] | None = None,
) -> int:
    """Convert NDJSON lines from `lines` and flush stream-feeder records to `out_stream`."""
    last_warning: bool | None = None
    emitted = 0
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        recs, last_warning = convert_tap_pass_to_stream_records(
            json.loads(s),
            h_resized_fallback=h_resized_fallback,
            last_warning=last_warning,
        )
        for rec in recs:
            out_stream.write(json.dumps(rec, sort_keys=True) + "\n")
            emitted += 1
        out_stream.flush()
    return emitted


def tail_file(
    path: Path,
    out_stream: TextIO,
    *,
    poll_s: float = 0.02,
    stop_after_idle_s: float | None = None,
    h_resized_fallback: list[list[float]] | None = None,
) -> int:
    """Tail an append-only NDJSON tap file live until idle timeout or EOF."""
    last_warning: bool | None = None
    emitted = 0
    last_activity = time.monotonic()
    while not path.exists():
        if stop_after_idle_s is not None and (time.monotonic() - last_activity) >= stop_after_idle_s:
            return 0
        time.sleep(poll_s)
    with path.open("r", encoding="utf-8") as fh:
        while True:
            line = fh.readline()
            if not line:
                if stop_after_idle_s is not None and (time.monotonic() - last_activity) >= stop_after_idle_s:
                    break
                time.sleep(poll_s)
                continue
            s = line.strip()
            if not s:
                continue
            last_activity = time.monotonic()
            recs, last_warning = convert_tap_pass_to_stream_records(
                json.loads(s),
                h_resized_fallback=h_resized_fallback,
                last_warning=last_warning,
            )
            for rec in recs:
                out_stream.write(json.dumps(rec, sort_keys=True) + "\n")
                emitted += 1
            out_stream.flush()
    return emitted


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Live VisionPilot observation tap -> someip_feeder NDJSON bridge")
    p.add_argument("--tail-file", help="Append-only NDJSON file to tail live (default: read stdin)")
    p.add_argument("--idle-stop-s", type=float, help="Optional idle timeout when tailing a file")
    args = p.parse_args(argv)
    if args.tail_file:
        tail_file(Path(args.tail_file), sys.stdout, stop_after_idle_s=args.idle_stop_s)
    else:
        stream_lines(sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

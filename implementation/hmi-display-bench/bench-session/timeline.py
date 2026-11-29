#!/usr/bin/env python3
"""Deterministic timeline builder for INC-HMI-001 SOME/IP feeding.

Joins validated `scene-form` JSON documents with optional real `score_interface.jsonl`
telemetry (`in.vehicle_speed` speed_mps -> km/h, `out.warning_request` requested bool)
and explicit fault-injection schedules (`warning_unavailable` toggles) into an ordered
sequence of `FeedEvent` records with zero synthetic scene values.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

HERE = Path(__file__).resolve().parent
BENCH_ROOT = HERE.parent
SCENE_FORM_DIR = BENCH_ROOT / "scene-form"
SCENE_CODEC_DIR = BENCH_ROOT / "scene-contract" / "codec"

for _p in (str(SCENE_FORM_DIR), str(SCENE_CODEC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scene_form  # noqa: E402
import scene_someip  # noqa: E402

SERVICE_DISPLAY_SCENE = 0x4DF2
EVENT_DISPLAY_SCENE = 0x8001

SERVICE_RENDERER_DATA = 0x4DF3
EVENT_VEHICLE_SPEED_EXT = 0x8001
EVENT_COLLISION_WARNING_EXT = 0x8002
EVENT_WARNING_UNAVAILABLE_EXT = 0x8003
EVENT_CURRENT_GEAR_EXT = 0x8004

MPS_TO_KMH = 3.6

_KIND_PRIORITY = {
    "current_gear": -1,
    "vehicle_speed": 0,
    "collision_warning": 1,
    "warning_unavailable": 2,
    "scene": 3,
}


class TimelineError(ValueError):
    """Raised when an input scene file, telemetry log, or schedule is invalid."""


@dataclass(frozen=True)
class FeedEvent:
    sim_time_s: float
    kind: str
    payload: dict[str, Any]


def load_scene_events(scene_file: Path) -> list[FeedEvent]:
    """Load and validate a `scene-form` JSON document into scene FeedEvents."""
    doc = scene_form.load(scene_file)
    events: list[FeedEvent] = []
    for seq, entry in enumerate(doc["scenes"], start=1):
        msg = entry["message"] if isinstance(entry, dict) and "message" in entry else entry
        fields = scene_someip.scene_form_message_to_fields(msg, sequence=seq)
        # Verify payload encodes cleanly before scheduling.
        scene_someip.encode_scene(fields)
        events.append(FeedEvent(sim_time_s=float(msg["captureTime"]), kind="scene", payload=fields))
    return events


def load_score_interface_events(
    jsonl_path: Path,
    *,
    min_sim_s: float | None = None,
    max_sim_s: float | None = None,
) -> list[FeedEvent]:
    """Extract real vehicle speed (km/h) and collision-warning transitions from `score_interface.jsonl`.

    Reads only observed bench interface rows:
      - `event == "in.vehicle_speed"`: uses `sim_s` and `speed_mps * 3.6` (non-negative finite).
      - `event == "out.warning_request"`: uses `issueTime_sim_s` (or `sim_s`) and `requested` (bool).
    """
    events: list[FeedEvent] = []
    last_warning: bool | None = None
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise TimelineError(f"{jsonl_path}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                continue
            ev = row.get("kind") or row.get("event")
            if ev == "in.vehicle_speed":
                sim_s = _opt_finite_float(row.get("sim_s"), f"{jsonl_path}:{line_no} sim_s")
                speed_mps = _opt_finite_float(row.get("speed_mps"), f"{jsonl_path}:{line_no} speed_mps")
                if sim_s is None or speed_mps is None:
                    continue
                if min_sim_s is not None and sim_s < min_sim_s:
                    continue
                if max_sim_s is not None and sim_s > max_sim_s:
                    continue
                speed_kmh = max(0.0, speed_mps * MPS_TO_KMH)
                events.append(FeedEvent(sim_time_s=sim_s, kind="vehicle_speed", payload={"speed_kmh": speed_kmh}))
            elif ev == "out.warning_request":
                sim_raw = row.get("issueTime_sim_s", row.get("sim_s"))
                sim_s = _opt_finite_float(sim_raw, f"{jsonl_path}:{line_no} issueTime_sim_s")
                requested = row.get("requested")
                if sim_s is None or not isinstance(requested, bool):
                    continue
                if min_sim_s is not None and sim_s < min_sim_s:
                    continue
                if max_sim_s is not None and sim_s > max_sim_s:
                    continue
                if last_warning is None or requested != last_warning:
                    last_warning = requested
                    events.append(
                        FeedEvent(sim_time_s=sim_s, kind="collision_warning", payload={"alert": requested})
                    )
    return events


def load_fault_schedule(schedule_path: Path) -> list[FeedEvent]:
    """Load explicit test fault-injection events (e.g. warning_unavailable or manual warning toggles)."""
    data = json.loads(schedule_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise TimelineError(f"{schedule_path}: expected JSON list of event objects")
    out: list[FeedEvent] = []
    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            raise TimelineError(f"{schedule_path}[{idx}]: expected object")
        sim_s = _req_finite_float(item.get("sim_time_s"), f"{schedule_path}[{idx}].sim_time_s")
        kind = item.get("kind")
        if kind == "vehicle_speed":
            speed_kmh = _req_finite_float(item.get("speed_kmh"), f"{schedule_path}[{idx}].speed_kmh")
            if speed_kmh < 0.0:
                raise TimelineError(f"{schedule_path}[{idx}]: speed_kmh must be >= 0")
            out.append(FeedEvent(sim_time_s=sim_s, kind=kind, payload={"speed_kmh": speed_kmh}))
        elif kind == "current_gear":
            gear = item.get("gear")
            if isinstance(gear, bool) or not isinstance(gear, int) or not (0 <= gear <= 3):
                raise TimelineError(f"{schedule_path}[{idx}].gear must be int in 0..3")
            out.append(FeedEvent(sim_time_s=sim_s, kind=kind, payload={"gear": gear}))
        elif kind in ("collision_warning", "warning_unavailable"):
            alert = item.get("alert")
            if not isinstance(alert, bool):
                raise TimelineError(f"{schedule_path}[{idx}].alert must be bool")
            out.append(FeedEvent(sim_time_s=sim_s, kind=kind, payload={"alert": alert}))
        else:
            raise TimelineError(f"{schedule_path}[{idx}]: unsupported kind {kind!r}")
    return out


def parse_stream_record(raw_line: str, next_scene_seq: int) -> tuple[FeedEvent, int]:
    """Parse one live NDJSON line into a FeedEvent for `--stream-stdin`."""
    row = json.loads(raw_line)
    if not isinstance(row, dict):
        raise TimelineError("stream line must be a JSON object")
    kind = row.get("kind")
    if kind == "scene":
        if "message" in row:
            fields = scene_someip.scene_form_message_to_fields(row["message"], sequence=next_scene_seq)
            sim_s = float(row["message"]["captureTime"])
        else:
            fields = scene_someip.validate_scene_fields(row["fields"])
            sim_s = fields["capture_time_sim_ms"] / 1000.0
        return FeedEvent(sim_time_s=sim_s, kind="scene", payload=fields), next_scene_seq + 1
    if kind == "vehicle_speed":
        sim_s = _req_finite_float(row.get("sim_time_s", 0.0), "sim_time_s")
        speed_kmh = _req_finite_float(row.get("speed_kmh"), "speed_kmh")
        if speed_kmh < 0.0:
            raise TimelineError("speed_kmh must be >= 0")
        return FeedEvent(sim_time_s=sim_s, kind="vehicle_speed", payload={"speed_kmh": speed_kmh}), next_scene_seq
    if kind == "current_gear":
        sim_s = _req_finite_float(row.get("sim_time_s", 0.0), "sim_time_s")
        gear = row.get("gear")
        if isinstance(gear, bool) or not isinstance(gear, int) or not (0 <= gear <= 3):
            raise TimelineError("current_gear.gear must be int in 0..3")
        return FeedEvent(sim_time_s=sim_s, kind=kind, payload={"gear": gear}), next_scene_seq
    if kind in ("collision_warning", "warning_unavailable"):
        sim_s = _req_finite_float(row.get("sim_time_s", 0.0), "sim_time_s")
        alert = row.get("alert")
        if not isinstance(alert, bool):
            raise TimelineError(f"{kind}.alert must be bool")
        return FeedEvent(sim_time_s=sim_s, kind=kind, payload={"alert": alert}), next_scene_seq
    raise TimelineError(f"unsupported stream kind {kind!r}")


def merge_timeline(sources: Iterable[Iterable[FeedEvent]]) -> list[FeedEvent]:
    """Merge event lists in deterministic `(sim_time_s, kind_priority, original_index)` order."""
    indexed: list[tuple[float, int, int, FeedEvent]] = []
    idx = 0
    for src in sources:
        for ev in src:
            if ev.kind not in _KIND_PRIORITY:
                raise TimelineError(f"unknown event kind {ev.kind!r}")
            indexed.append((ev.sim_time_s, _KIND_PRIORITY[ev.kind], idx, ev))
            idx += 1
    indexed.sort(key=lambda t: (t[0], t[1], t[2]))
    return [t[3] for t in indexed]


def encode_feed_event(event: FeedEvent) -> tuple[int, int, bytes]:
    """Encode a FeedEvent into `(service_id, event_id, someip_payload_bytes)`."""
    if event.kind == "scene":
        return SERVICE_DISPLAY_SCENE, EVENT_DISPLAY_SCENE, scene_someip.encode_scene(event.payload)
    if event.kind == "vehicle_speed":
        return SERVICE_RENDERER_DATA, EVENT_VEHICLE_SPEED_EXT, scene_someip.encode_vehicle_speed_ext(
            event.payload["speed_kmh"]
        )
    if event.kind == "collision_warning":
        return SERVICE_RENDERER_DATA, EVENT_COLLISION_WARNING_EXT, scene_someip.encode_telltale_alert(
            event.payload["alert"]
        )
    if event.kind == "warning_unavailable":
        return SERVICE_RENDERER_DATA, EVENT_WARNING_UNAVAILABLE_EXT, scene_someip.encode_telltale_alert(
            event.payload["alert"]
        )
    if event.kind == "current_gear":
        return SERVICE_RENDERER_DATA, EVENT_CURRENT_GEAR_EXT, scene_someip.encode_current_gear_ext(
            event.payload["gear"]
        )
    raise TimelineError(f"unsupported event kind {event.kind!r}")


def _opt_finite_float(val: Any, label: str) -> float | None:
    if val is None or isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    fval = float(val)
    if not math.isfinite(fval):
        raise TimelineError(f"{label}: non-finite value {val!r}")
    return fval


def _req_finite_float(val: Any, label: str) -> float:
    out = _opt_finite_float(val, label)
    if out is None:
        raise TimelineError(f"{label}: expected finite number, got {val!r}")
    return out

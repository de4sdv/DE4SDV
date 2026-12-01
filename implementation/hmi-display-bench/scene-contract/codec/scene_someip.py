#!/usr/bin/env python3
"""Independent SOME/IP struct codec for INC-HMI-001 DisplaySceneMessage and HAR vehicle data.

Encodes and decodes:
  - Service 0x4df2, event 0x8001 (`de4sdv.hmi.v1.DisplaySceneMessage`):
    big-endian, length_field_size ZERO on the outer struct, 4-byte byte-length prefix on
    each FLOAT32/UINT32 dynamic array.
  - Service 0x4df3, events 0x8001..0x8003 (HAR external vehicle data):
    - vehicle_speed_ext: UINT32 speed + FLOAT32 precise_speed (8 bytes, big-endian)
    - collision_warning_ext / warning_unavailable_ext: BOOLEAN alert (1 byte, 0 or 1)

Strict validation: rejects NaN/Inf, mismatched parallel arrays, over-bound array lengths,
invalid acted-on combinations (`has_acted_on` vs `< 150.0 m` distance), truncated buffers,
and trailing bytes.
"""

from __future__ import annotations

import math
import struct
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = 1
LANE_POINTS_MAX = 128
PATH_POINTS_MAX = 64
SCENE_OBJECTS_MAX = 32
ACTED_ON_DISTANCE_LIMIT_M = 150.0

FIELD_ORDER = (
    "schema_version",
    "sequence",
    "capture_time_sim_ms",
    "lane_ahead_m",
    "lane_left_m",
    "path_ahead_m",
    "path_left_m",
    "object_ahead_m",
    "object_left_m",
    "object_level",
    "has_acted_on",
    "acted_on_distance_m",
    "acted_on_speed_mps",
)


class SceneCodecError(ValueError):
    """Raised when a scene payload or field set violates the SOME/IP contract."""

    def __init__(self, message: str, offset: int | None = None) -> None:
        super().__init__(f"{message} at byte {offset}" if offset is not None else message)
        self.offset = offset


def _check_u32(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise SceneCodecError(f"{name}: expected int, got {type(value).__name__}")
    if not 0 <= value <= 0xFFFFFFFF:
        raise SceneCodecError(f"{name}: {value} outside uint32 range")
    return value


def _check_f32(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SceneCodecError(f"{name}: expected number, got {type(value).__name__}")
    fval = float(value)
    if not math.isfinite(fval):
        raise SceneCodecError(f"{name}: must be finite, got {value!r}")
    # Round-trip through IEEE-754 binary32 to reject overflow to +/-inf.
    packed = struct.pack(">f", fval)
    unpacked = struct.unpack(">f", packed)[0]
    if not math.isfinite(unpacked):
        raise SceneCodecError(f"{name}: overflows float32: {value!r}")
    return unpacked


def _encode_f32_array(name: str, values: Sequence[Any], max_count: int) -> bytes:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise SceneCodecError(f"{name}: expected sequence, got {type(values).__name__}")
    if len(values) > max_count:
        raise SceneCodecError(f"{name}: {len(values)} exceeds max {max_count}")
    body = b"".join(struct.pack(">f", _check_f32(f"{name}[{i}]", v)) for i, v in enumerate(values))
    return struct.pack(">I", len(body)) + body


def _encode_u32_array(name: str, values: Sequence[Any], max_count: int) -> bytes:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise SceneCodecError(f"{name}: expected sequence, got {type(values).__name__}")
    if len(values) > max_count:
        raise SceneCodecError(f"{name}: {len(values)} exceeds max {max_count}")
    body = b"".join(struct.pack(">I", _check_u32(f"{name}[{i}]", v)) for i, v in enumerate(values))
    return struct.pack(">I", len(body)) + body


def validate_scene_fields(fields: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize a DisplaySceneMessage field dict."""
    extra = [k for k in fields if k not in FIELD_ORDER]
    if extra:
        raise SceneCodecError(f"unexpected fields: {', '.join(extra)}")
    missing = [k for k in FIELD_ORDER if k not in fields]
    if missing:
        raise SceneCodecError(f"missing fields: {', '.join(missing)}")

    schema_version = _check_u32("schema_version", fields["schema_version"])
    if schema_version != SCHEMA_VERSION:
        raise SceneCodecError(f"schema_version: expected {SCHEMA_VERSION}, got {schema_version}")
    sequence = _check_u32("sequence", fields["sequence"])
    if sequence < 1:
        raise SceneCodecError(f"sequence: must be >= 1, got {sequence}")
    capture_time_sim_ms = _check_u32("capture_time_sim_ms", fields["capture_time_sim_ms"])

    lane_ahead = [_check_f32(f"lane_ahead_m[{i}]", v) for i, v in enumerate(fields["lane_ahead_m"])]
    lane_left = [_check_f32(f"lane_left_m[{i}]", v) for i, v in enumerate(fields["lane_left_m"])]
    if len(lane_ahead) != len(lane_left):
        raise SceneCodecError(f"lane array length mismatch: {len(lane_ahead)} vs {len(lane_left)}")
    if len(lane_ahead) > LANE_POINTS_MAX:
        raise SceneCodecError(f"lane_ahead_m: {len(lane_ahead)} exceeds max {LANE_POINTS_MAX}")

    path_ahead = [_check_f32(f"path_ahead_m[{i}]", v) for i, v in enumerate(fields["path_ahead_m"])]
    path_left = [_check_f32(f"path_left_m[{i}]", v) for i, v in enumerate(fields["path_left_m"])]
    if len(path_ahead) != len(path_left):
        raise SceneCodecError(f"path array length mismatch: {len(path_ahead)} vs {len(path_left)}")
    if len(path_ahead) > PATH_POINTS_MAX:
        raise SceneCodecError(f"path_ahead_m: {len(path_ahead)} exceeds max {PATH_POINTS_MAX}")

    obj_ahead = [_check_f32(f"object_ahead_m[{i}]", v) for i, v in enumerate(fields["object_ahead_m"])]
    obj_left = [_check_f32(f"object_left_m[{i}]", v) for i, v in enumerate(fields["object_left_m"])]
    obj_level = [_check_u32(f"object_level[{i}]", v) for i, v in enumerate(fields["object_level"])]
    if not (len(obj_ahead) == len(obj_left) == len(obj_level)):
        raise SceneCodecError(
            f"object array length mismatch: {len(obj_ahead)}, {len(obj_left)}, {len(obj_level)}"
        )
    if len(obj_ahead) > SCENE_OBJECTS_MAX:
        raise SceneCodecError(f"object_ahead_m: {len(obj_ahead)} exceeds max {SCENE_OBJECTS_MAX}")

    has_acted_on = _check_u32("has_acted_on", fields["has_acted_on"])
    if has_acted_on not in (0, 1):
        raise SceneCodecError(f"has_acted_on: expected 0 or 1, got {has_acted_on}")
    acted_dist = _check_f32("acted_on_distance_m", fields["acted_on_distance_m"])
    acted_speed = _check_f32("acted_on_speed_mps", fields["acted_on_speed_mps"])

    if has_acted_on == 1:
        if acted_dist < 0.0 or acted_dist >= ACTED_ON_DISTANCE_LIMIT_M:
            raise SceneCodecError(
                f"acted_on_distance_m: expected 0 <= d < {ACTED_ON_DISTANCE_LIMIT_M}, got {acted_dist}"
            )
    else:
        if acted_dist != 0.0 or acted_speed != 0.0:
            raise SceneCodecError("acted_on_distance_m and acted_on_speed_mps must be 0.0 when has_acted_on == 0")

    return {
        "schema_version": schema_version,
        "sequence": sequence,
        "capture_time_sim_ms": capture_time_sim_ms,
        "lane_ahead_m": lane_ahead,
        "lane_left_m": lane_left,
        "path_ahead_m": path_ahead,
        "path_left_m": path_left,
        "object_ahead_m": obj_ahead,
        "object_left_m": obj_left,
        "object_level": obj_level,
        "has_acted_on": has_acted_on,
        "acted_on_distance_m": acted_dist,
        "acted_on_speed_mps": acted_speed,
    }


def encode_scene(fields: Mapping[str, Any]) -> bytes:
    """Encode validated DisplaySceneMessage fields into big-endian SOME/IP bytes."""
    v = validate_scene_fields(fields)
    parts = [
        struct.pack(">III", v["schema_version"], v["sequence"], v["capture_time_sim_ms"]),
        _encode_f32_array("lane_ahead_m", v["lane_ahead_m"], LANE_POINTS_MAX),
        _encode_f32_array("lane_left_m", v["lane_left_m"], LANE_POINTS_MAX),
        _encode_f32_array("path_ahead_m", v["path_ahead_m"], PATH_POINTS_MAX),
        _encode_f32_array("path_left_m", v["path_left_m"], PATH_POINTS_MAX),
        _encode_f32_array("object_ahead_m", v["object_ahead_m"], SCENE_OBJECTS_MAX),
        _encode_f32_array("object_left_m", v["object_left_m"], SCENE_OBJECTS_MAX),
        _encode_u32_array("object_level", v["object_level"], SCENE_OBJECTS_MAX),
        struct.pack(">Iff", v["has_acted_on"], v["acted_on_distance_m"], v["acted_on_speed_mps"]),
    ]
    return b"".join(parts)


def _read_u32(buf: bytes, offset: int, name: str) -> tuple[int, int]:
    if offset + 4 > len(buf):
        raise SceneCodecError(f"truncated uint32 {name}", offset)
    return struct.unpack_from(">I", buf, offset)[0], offset + 4


def _read_f32(buf: bytes, offset: int, name: str) -> tuple[float, int]:
    if offset + 4 > len(buf):
        raise SceneCodecError(f"truncated float32 {name}", offset)
    val = struct.unpack_from(">f", buf, offset)[0]
    if not math.isfinite(val):
        raise SceneCodecError(f"non-finite float32 {name}: {val!r}", offset)
    return val, offset + 4


def _read_array(buf: bytes, offset: int, name: str, fmt: str, max_count: int) -> tuple[list[Any], int]:
    byte_len, offset = _read_u32(buf, offset, f"{name}.length")
    if byte_len % 4 != 0:
        raise SceneCodecError(f"{name}: byte length {byte_len} not divisible by 4", offset - 4)
    count = byte_len // 4
    if count > max_count:
        raise SceneCodecError(f"{name}: count {count} exceeds max {max_count}", offset - 4)
    if offset + byte_len > len(buf):
        raise SceneCodecError(f"truncated array {name} ({byte_len} bytes)", offset)
    values = list(struct.unpack_from(f">{count}{fmt}", buf, offset)) if count else []
    if fmt == "f":
        for idx, val in enumerate(values):
            if not math.isfinite(val):
                raise SceneCodecError(f"non-finite float32 {name}[{idx}]", offset + idx * 4)
    return values, offset + byte_len


def decode_scene(buf: bytes) -> dict[str, Any]:
    """Decode big-endian SOME/IP bytes into validated DisplaySceneMessage fields."""
    offset = 0
    schema_version, offset = _read_u32(buf, offset, "schema_version")
    sequence, offset = _read_u32(buf, offset, "sequence")
    capture_time_sim_ms, offset = _read_u32(buf, offset, "capture_time_sim_ms")
    lane_ahead, offset = _read_array(buf, offset, "lane_ahead_m", "f", LANE_POINTS_MAX)
    lane_left, offset = _read_array(buf, offset, "lane_left_m", "f", LANE_POINTS_MAX)
    path_ahead, offset = _read_array(buf, offset, "path_ahead_m", "f", PATH_POINTS_MAX)
    path_left, offset = _read_array(buf, offset, "path_left_m", "f", PATH_POINTS_MAX)
    obj_ahead, offset = _read_array(buf, offset, "object_ahead_m", "f", SCENE_OBJECTS_MAX)
    obj_left, offset = _read_array(buf, offset, "object_left_m", "f", SCENE_OBJECTS_MAX)
    obj_level, offset = _read_array(buf, offset, "object_level", "I", SCENE_OBJECTS_MAX)
    has_acted_on, offset = _read_u32(buf, offset, "has_acted_on")
    acted_dist, offset = _read_f32(buf, offset, "acted_on_distance_m")
    acted_speed, offset = _read_f32(buf, offset, "acted_on_speed_mps")
    if offset != len(buf):
        raise SceneCodecError(f"unexpected {len(buf) - offset} trailing byte(s)", offset)
    return validate_scene_fields({
        "schema_version": schema_version,
        "sequence": sequence,
        "capture_time_sim_ms": capture_time_sim_ms,
        "lane_ahead_m": lane_ahead,
        "lane_left_m": lane_left,
        "path_ahead_m": path_ahead,
        "path_left_m": path_left,
        "object_ahead_m": obj_ahead,
        "object_left_m": obj_left,
        "object_level": obj_level,
        "has_acted_on": has_acted_on,
        "acted_on_distance_m": acted_dist,
        "acted_on_speed_mps": acted_speed,
    })


def scene_form_message_to_fields(message: Mapping[str, Any], sequence: int) -> dict[str, Any]:
    """Convert one `scene_form.py` message dict into DisplaySceneMessage wire fields."""
    capture_s = float(message["captureTime"])
    if not math.isfinite(capture_s) or capture_s < 0.0:
        raise SceneCodecError(f"captureTime must be finite and >= 0, got {capture_s!r}")
    capture_ms = round(capture_s * 1000.0)
    lane_pts = message["lanePoints"]
    path_pts = message["pathPoints"]
    objs = message["sceneObjects"]
    has_acted = 1 if "actedOnObjectDistance" in message else 0
    return validate_scene_fields({
        "schema_version": SCHEMA_VERSION,
        "sequence": sequence,
        "capture_time_sim_ms": capture_ms,
        "lane_ahead_m": [p["ahead"] for p in lane_pts],
        "lane_left_m": [p["left"] for p in lane_pts],
        "path_ahead_m": [p["ahead"] for p in path_pts],
        "path_left_m": [p["left"] for p in path_pts],
        "object_ahead_m": [o["objectPosition"]["ahead"] for o in objs],
        "object_left_m": [o["objectPosition"]["left"] for o in objs],
        "object_level": [o["level"] for o in objs],
        "has_acted_on": has_acted,
        "acted_on_distance_m": float(message["actedOnObjectDistance"]) if has_acted else 0.0,
        "acted_on_speed_mps": float(message["actedOnObjectSpeed"]) if has_acted else 0.0,
    })


def fields_to_scene_form_message(fields: Mapping[str, Any]) -> dict[str, Any]:
    """Convert DisplaySceneMessage wire fields back into a `scene_form.py` message dict."""
    v = validate_scene_fields(fields)
    msg: dict[str, Any] = {
        "captureTime": v["capture_time_sim_ms"] / 1000.0,
        "lanePoints": [
            {"ahead": a, "left": l} for a, l in zip(v["lane_ahead_m"], v["lane_left_m"])
        ],
        "pathPoints": [
            {"ahead": a, "left": l} for a, l in zip(v["path_ahead_m"], v["path_left_m"])
        ],
        "sceneObjects": [
            {"objectPosition": {"ahead": a, "left": l}, "level": int(lvl)}
            for a, l, lvl in zip(v["object_ahead_m"], v["object_left_m"], v["object_level"])
        ],
    }
    if v["has_acted_on"] == 1:
        msg["actedOnObjectDistance"] = v["acted_on_distance_m"]
        msg["actedOnObjectSpeed"] = v["acted_on_speed_mps"]
    return msg


def encode_vehicle_speed_ext(speed_kmh: float) -> bytes:
    """Encode service 0x4df3 event 0x8001 (`com.sdv.google.display_safety.VehicleSpeed`)."""
    precise = _check_f32("precise_speed", speed_kmh)
    if precise < 0.0:
        raise SceneCodecError(f"speed_kmh must be >= 0, got {precise}")
    whole = _check_u32("speed", int(round(precise)))
    return struct.pack(">If", whole, precise)


def decode_vehicle_speed_ext(buf: bytes) -> tuple[int, float]:
    if len(buf) != 8:
        raise SceneCodecError(f"vehicle_speed_ext expects 8 bytes, got {len(buf)}", 0)
    whole, precise = struct.unpack(">If", buf)
    if not math.isfinite(precise) or precise < 0.0:
        raise SceneCodecError(f"invalid precise_speed {precise!r}", 4)
    return whole, precise


def encode_telltale_alert(alert: bool) -> bytes:
    """Encode service 0x4df3 events 0x8002/0x8003 (`com.sdv.google.display_safety.TellTaleStatus`)."""
    if not isinstance(alert, bool):
        raise SceneCodecError(f"alert: expected bool, got {type(alert).__name__}")
    return struct.pack(">B", 1 if alert else 0)


def decode_telltale_alert(buf: bytes) -> bool:
    if len(buf) != 1:
        raise SceneCodecError(f"telltale_alert expects 1 byte, got {len(buf)}", 0)
    raw = buf[0]
    if raw not in (0, 1):
        raise SceneCodecError(f"telltale_alert byte must be 0 or 1, got {raw}", 0)
    return raw == 1


def encode_current_gear_ext(gear: int) -> bytes:
    """Encode service 0x4df3 event 0x8004 (`com.sdv.google.display_safety.CurrentGear`)."""
    if isinstance(gear, bool) or not isinstance(gear, int) or not (0 <= gear <= 3):
        raise SceneCodecError(f"gear must be int in 0..3 (P/R/N/D), got {gear!r}")
    return struct.pack(">B", gear)


def decode_current_gear_ext(buf: bytes) -> int:
    if len(buf) != 1:
        raise SceneCodecError(f"current_gear_ext expects 1 byte, got {len(buf)}", 0)
    raw = buf[0]
    if raw not in (0, 1, 2, 3):
        raise SceneCodecError(f"current_gear_ext byte must be in 0..3, got {raw}", 0)
    return raw

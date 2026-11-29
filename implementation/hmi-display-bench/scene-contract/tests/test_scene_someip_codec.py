"""Codec round-trip and malformed-wire refusal tests for INC-HMI-001 scene-contract."""

from __future__ import annotations

import copy
import math
import struct
import sys
from pathlib import Path

import pytest

CONTRACT_ROOT = Path(__file__).resolve().parent.parent
BENCH_ROOT = CONTRACT_ROOT.parent
if str(CONTRACT_ROOT) not in sys.path:
    sys.path.insert(0, str(CONTRACT_ROOT))

import scene_form  # noqa: E402  (on pythonpath via implementation/hmi-display-bench/scene-form)
from codec import scene_someip as codec  # noqa: E402

STAND_IN = BENCH_ROOT / "scene-stand-in" / "scenes" / "first-look-stand-in.json"
REPLAY_RUN1 = BENCH_ROOT / "scene-replay" / "scenes" / "replay-20261119-score-run1.json"


def _sample_fields(has_acted_on: int = 1) -> dict:
    return {
        "schema_version": 1,
        "sequence": 7,
        "capture_time_sim_ms": 12450,
        "lane_ahead_m": [5.0, 20.0, 45.0],
        "lane_left_m": [1.75, 1.75, 1.75],
        "path_ahead_m": [0.0, 15.0, 30.0],
        "path_left_m": [0.0, 0.0, -0.25],
        "object_ahead_m": [38.5, 52.0],
        "object_left_m": [0.0, -3.5],
        "object_level": [1, 2],
        "has_acted_on": has_acted_on,
        "acted_on_distance_m": 38.5 if has_acted_on else 0.0,
        "acted_on_speed_mps": -11.25 if has_acted_on else 0.0,
    }


def test_scene_round_trip_with_and_without_acted_on() -> None:
    for flag in (1, 0):
        fields = _sample_fields(has_acted_on=flag)
        raw = codec.encode_scene(fields)
        decoded = codec.decode_scene(raw)
        assert decoded == fields


@pytest.mark.parametrize("scene_file", [STAND_IN, REPLAY_RUN1])
def test_committed_scene_files_round_trip_through_someip_wire(scene_file: Path) -> None:
    loaded = scene_form.load(scene_file)
    assert loaded["scenes"], scene_file
    for idx, entry in enumerate(loaded["scenes"], start=1):
        msg = entry["message"]
        fields = codec.scene_form_message_to_fields(msg, sequence=idx)
        decoded = codec.decode_scene(codec.encode_scene(fields))
        assert decoded == fields
        reconstructed = codec.fields_to_scene_form_message(decoded)
        assert reconstructed["captureTime"] == pytest.approx(msg["captureTime"], abs=1e-3)
        assert len(reconstructed["lanePoints"]) == len(msg["lanePoints"])
        assert len(reconstructed["pathPoints"]) == len(msg["pathPoints"])
        assert len(reconstructed["sceneObjects"]) == len(msg["sceneObjects"])
        assert ("actedOnObjectDistance" in reconstructed) == ("actedOnObjectDistance" in msg)
        if "actedOnObjectDistance" in msg:
            assert reconstructed["actedOnObjectDistance"] == pytest.approx(
                msg["actedOnObjectDistance"], rel=1e-6, abs=1e-5
            )
            assert reconstructed["actedOnObjectSpeed"] == pytest.approx(
                msg["actedOnObjectSpeed"], rel=1e-6, abs=1e-5
            )


def test_refuses_mismatched_lengths_and_over_bounds() -> None:
    bad = _sample_fields()
    bad["lane_left_m"] = [1.75]
    with pytest.raises(codec.SceneCodecError, match="lane array length mismatch"):
        codec.encode_scene(bad)

    over = _sample_fields()
    over["lane_ahead_m"] = [1.0] * (codec.LANE_POINTS_MAX + 1)
    over["lane_left_m"] = [0.0] * (codec.LANE_POINTS_MAX + 1)
    with pytest.raises(codec.SceneCodecError, match="exceeds max"):
        codec.encode_scene(over)


def test_refuses_acted_on_distance_at_or_above_150m_and_non_finite() -> None:
    at_limit = _sample_fields(has_acted_on=1)
    at_limit["acted_on_distance_m"] = 150.0
    with pytest.raises(codec.SceneCodecError, match="150.0"):
        codec.encode_scene(at_limit)

    dirty_off = _sample_fields(has_acted_on=0)
    dirty_off["acted_on_distance_m"] = 12.0
    with pytest.raises(codec.SceneCodecError, match="must be 0.0"):
        codec.encode_scene(dirty_off)

    nan_case = _sample_fields(has_acted_on=1)
    nan_case["acted_on_speed_mps"] = math.nan
    with pytest.raises(codec.SceneCodecError, match="finite"):
        codec.encode_scene(nan_case)


def test_decoder_refuses_truncated_trailing_or_bad_length_wire_bytes() -> None:
    raw = codec.encode_scene(_sample_fields())
    with pytest.raises(codec.SceneCodecError, match="truncated"):
        codec.decode_scene(raw[:-1])
    with pytest.raises(codec.SceneCodecError, match="trailing"):
        codec.decode_scene(raw + b"\x00")
    corrupt = bytearray(raw)
    struct.pack_into(">I", corrupt, 12, 5)  # lane_ahead_m length not divisible by 4
    with pytest.raises(codec.SceneCodecError, match="not divisible by 4"):
        codec.decode_scene(bytes(corrupt))


def test_renderer_vehicle_data_ext_codecs() -> None:
    raw_speed = codec.encode_vehicle_speed_ext(62.5)
    assert len(raw_speed) == 8
    whole, precise = codec.decode_vehicle_speed_ext(raw_speed)
    assert whole == 62
    assert precise == pytest.approx(62.5)

    assert codec.decode_telltale_alert(codec.encode_telltale_alert(True)) is True
    assert codec.decode_telltale_alert(codec.encode_telltale_alert(False)) is False
    with pytest.raises(codec.SceneCodecError):
        codec.decode_telltale_alert(b"\x02")
    with pytest.raises(codec.SceneCodecError):
        codec.encode_vehicle_speed_ext(-1.0)

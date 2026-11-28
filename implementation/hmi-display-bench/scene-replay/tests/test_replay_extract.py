"""Tests of the extraction of the candidate's logged values per frame (INC-HMI-001 slice 10b, the replay).

extract_rerun_frames.py runs with Rerun's reader, which lives only in the lane's own venv (owner decision of
2026-11-27). The tests make a tiny recording with the same SDK (replay_testkit_recording.py, the entity paths and
archetypes of the candidate's logger) and read the extraction's output, both through the interpreter named by
DE4SDV_RERUN_PYTHON; without it they skip, and a run on the test VM counts a skip as a failure. The expected values
are the testkit's values as float32, written here by hand.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "extract_rerun_frames.py"
MAKER = HERE / "replay_testkit_recording.py"
DISTANCE = "/fusion/cipo/distance_m"
SPEED = "/fusion/cipo/velocity_ms"
PATH = "/bev/filtered_path"
WAYPOINTS = "/images/cropped/auto_steer_waypoints"
BOXES = "/images/cropped/auto_speed_detections"
RAW = "/images/raw"


def _rerun_python() -> str:
    python = os.environ.get("DE4SDV_RERUN_PYTHON")
    if not python:
        pytest.skip("DE4SDV_RERUN_PYTHON is not set: Rerun's reader lives only in the lane's venv")
    return python


def _env() -> dict:
    return {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}


def _make(folder: Path, name: str, *extra: str) -> Path:
    path = folder / name
    made = subprocess.run([_rerun_python(), str(MAKER), str(path), *extra], env=_env(), capture_output=True, text=True)
    assert made.returncode == 0, f"the test recording was not made: {made.stderr}"
    return path


def _extract(recording: Path, out: Path) -> subprocess.CompletedProcess:
    assert SCRIPT.is_file(), f"the extraction script is missing: {SCRIPT}"
    return subprocess.run([_rerun_python(), str(SCRIPT), str(recording), str(out)], env=_env(), capture_output=True,
                          text=True)


@pytest.fixture(scope="module")
def extracted(tmp_path_factory) -> tuple[Path, dict]:
    folder = tmp_path_factory.mktemp("replay-extract")
    recording = _make(folder, "testkit.rrd")
    out = folder / "frames.json"
    run = _extract(recording, out)
    assert run.returncode == 0, f"the extraction failed: {run.stderr}"
    assert out.is_file(), "the extraction wrote no frames file"
    return recording, json.loads(out.read_text(encoding="utf-8"))


def _frame(document: dict, frame_id: int) -> dict:
    frames = {frame.get("frame"): frame for frame in document.get("frames", [])}
    return frames.get(frame_id, {}).get("entities", {})


def test_replay_extract_names_the_recording_and_its_frame_ids(extracted):
    recording, document = extracted
    data = recording.read_bytes()
    assert document.get("recording") == {"file": "testkit.rrd", "bytes": len(data),
                                          "sha256": hashlib.sha256(data).hexdigest()}
    assert document.get("frameIds") == [2, 3, 4, 5]


def test_replay_extract_gives_the_fused_values_verbatim(extracted):
    _, document = extracted
    entities = _frame(document, 2)
    assert (entities.get(DISTANCE, {}).get("Scalars:scalars"), entities.get(SPEED, {}).get("Scalars:scalars")) \
        == ([42.5], [-1.25])
    assert _frame(document, 5).get(DISTANCE, {}).get("Scalars:scalars") == [70.25]


def test_replay_extract_gives_the_filtered_cross_track_error(extracted):
    _, document = extracted
    assert _frame(document, 2).get("/fusion/lateral/cte_m", {}).get("Scalars:scalars") == [-0.125]


def test_replay_extract_gives_the_path_strip_as_logged_float32(extracted):
    _, document = extracted
    assert _frame(document, 2).get(PATH, {}).get("LineStrips2D:strips") == [
        [[-0.10000000149011612, -2.0], [-0.20000000298023224, -21.0], [-0.4000000059604645, -40.0]]]


def test_replay_extract_gives_the_autosteer_pixel_points(extracted):
    _, document = extracted
    assert _frame(document, 2).get(WAYPOINTS, {}).get("Points2D:positions") == [[512.0, 0.0], [520.0, 511.0]]
    assert _frame(document, 2).get("/inference/auto_steer/num_waypoints", {}).get("Scalars:scalars") == [2.0]


def test_replay_extract_gives_the_boxes_with_their_labels(extracted):
    _, document = extracted
    boxes = _frame(document, 2).get(BOXES, {})
    assert {key: boxes.get(key) for key in ("Boxes2D:centers", "Boxes2D:half_sizes", "Boxes2D:labels")} == {
        "Boxes2D:centers": [[12.5, 24.0], [22.5, 24.0]], "Boxes2D:half_sizes": [[2.5, 4.0], [2.5, 4.0]],
        "Boxes2D:labels": ["cls1", "cls2"]}


def test_replay_extract_gives_the_raw_image_size_and_no_image_bytes(extracted):
    _, document = extracted
    raw = _frame(document, 2).get(RAW, {})
    assert (raw.get("Image:format", {}).get("width"), raw.get("Image:format", {}).get("height")) == (4, 2)
    assert "Image:buffer" not in raw
    assert "/images/cropped" not in _frame(document, 2) and "/images/warped_bev" not in _frame(document, 2)


def test_replay_extract_gives_the_log_time_of_each_entity_row(extracted):
    _, document = extracted
    log_time = _frame(document, 2).get(DISTANCE, {}).get("logTimeNs")
    assert isinstance(log_time, int) and log_time > 1_700_000_000_000_000_000


def test_replay_extract_leaves_out_an_entity_that_a_frame_does_not_log(extracted):
    _, document = extracted
    assert BOXES not in _frame(document, 3)
    assert BOXES in _frame(document, 4)


def test_replay_extract_ignores_the_unused_entities(extracted):
    _, document = extracted
    assert sorted(_frame(document, 2)) == sorted(
        [DISTANCE, SPEED, "/fusion/lateral/cte_m", PATH, WAYPOINTS, "/inference/auto_steer/num_waypoints", BOXES,
         RAW])


def test_replay_extract_refuses_an_entity_logged_twice_in_one_frame(tmp_path):
    recording = _make(tmp_path, "repeat.rrd", "--repeat-distance")
    out = tmp_path / "frames.json"
    run = _extract(recording, out)
    assert run.returncode == 1 and "one row per entity per frame" in run.stderr
    assert not out.exists()

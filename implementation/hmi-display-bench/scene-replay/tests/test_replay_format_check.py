"""Tests of the format check of the candidate's Rerun recordings (INC-HMI-001 slice 10b, the replay).

The format check runs with Rerun's reader, a test-side tool that lives only in the lane's own venv (owner decision
of 2026-11-27), never in the CI venv. These tests make a tiny recording with the same SDK and run the check on it,
both through the interpreter named by DE4SDV_RERUN_PYTHON. Without it they skip; a run on the test VM sets it, and a
skip there counts as a failed run. The expected values are written here by hand from the recording that
replay_testkit_recording.py makes, never computed by the code under test.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "rerun_format_check.py"
MAKER = HERE / "replay_testkit_recording.py"
#: The version that the header of both recordings names (bytes 00 22 01 00 after "RRF2") and that the bench's
#: build pinned for the candidate's logger (score-build/pins.sh, Rerun C++ SDK 0.34.1).
READER_VERSION = "0.34.1"
DISTANCE = "/fusion/cipo/distance_m"
SPEED = "/fusion/cipo/velocity_ms"
DETECTIONS = "/images/cropped/auto_speed_detections"


def _rerun_python() -> str:
    python = os.environ.get("DE4SDV_RERUN_PYTHON")
    if not python:
        pytest.skip("DE4SDV_RERUN_PYTHON is not set: Rerun's reader lives only in the lane's venv")
    return python


def _env() -> dict:
    return {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}


@pytest.fixture(scope="module")
def recordings(tmp_path_factory) -> list[Path]:
    python = _rerun_python()
    folder = tmp_path_factory.mktemp("replay-format")
    paths = [folder / "first.rrd", folder / "second.rrd"]
    for path in paths:
        made = subprocess.run([python, str(MAKER), str(path)], env=_env(), capture_output=True, text=True)
        assert made.returncode == 0, f"the test recording was not made: {made.stderr}"
        assert path.is_file(), f"the test recording is missing: {path}"
    return paths


@pytest.fixture(scope="module")
def report(recordings) -> dict:
    assert SCRIPT.is_file(), f"the format check script is missing: {SCRIPT}"
    run = subprocess.run([_rerun_python(), str(SCRIPT), *map(str, recordings)], env=_env(), capture_output=True,
                         text=True)
    assert run.returncode == 0, f"the format check failed: {run.stderr}"
    return json.loads(run.stdout)


def _first(report: dict) -> dict:
    files = report.get("files", [])
    assert files, "the report holds no file"
    return files[0]


def test_replay_format_check_names_the_reader_version(report):
    assert report.get("reader", {}).get("rerunSdkVersion") == READER_VERSION


def test_replay_format_check_reads_exactly_the_files_named(report, recordings):
    assert [entry.get("path") for entry in report.get("files", [])] == [str(path) for path in recordings]


def test_replay_format_check_gives_size_and_sha256_of_each_file(report, recordings):
    expected = [(len(path.read_bytes()), hashlib.sha256(path.read_bytes()).hexdigest()) for path in recordings]
    assert [(entry.get("bytes"), entry.get("sha256")) for entry in report.get("files", [])] == expected


def test_replay_format_check_gives_the_store_info(report):
    stores = _first(report).get("recordings")
    assert [store.get("applicationId") for store in stores or []] == ["replay_testkit"]
    assert all(store.get("recordingId") for store in stores)


def test_replay_format_check_gives_every_timeline_with_type_and_range(report):
    timelines = _first(report).get("timelines", {})
    assert sorted(timelines) == ["frame", "log_time"]
    assert timelines["frame"] == {"type": "int64", "min": 2, "max": 5, "values": 4}
    assert timelines["log_time"]["type"] == "timestamp[ns]"
    assert timelines["log_time"]["min"] <= timelines["log_time"]["max"]


def test_replay_format_check_gives_archetypes_components_and_counts_of_an_entity(report):
    entity = _first(report).get("entities", {}).get(DISTANCE)
    assert entity == {"static": False, "archetypes": ["rerun.archetypes.Scalars"], "components": ["Scalars:scalars"],
                      "rows": 4, "frames": 4}


def test_replay_format_check_counts_the_frames_that_have_each_entity(report):
    entities = _first(report).get("entities", {})
    assert {path: entities.get(path, {}).get("frames") for path in (DISTANCE, DETECTIONS, "/bev/filtered_path")} \
        == {DISTANCE: 4, DETECTIONS: 2, "/bev/filtered_path": 4}


def test_replay_format_check_gives_the_first_three_rows_of_each_scalar_entity(report):
    rows = _first(report).get("scalarFirstRows", {})
    assert [(row["frame"], row["values"]) for row in rows.get(DISTANCE, [])] == [(2, [42.5]), (3, [150.0]),
                                                                                  (4, [61.0])]
    assert [(row["frame"], row["values"]) for row in rows.get(SPEED, [])] == [(2, [-1.25]), (3, [0.0]), (4, [0.5])]


def test_replay_format_check_gives_min_and_max_of_the_fused_distance(report):
    assert _first(report).get("fusedDistance") == {"entity": DISTANCE, "min": 42.5, "max": 150.0}


def test_replay_format_check_gives_the_detection_labels_and_frames_with_a_detection(report):
    assert _first(report).get("detections") == {"entity": DETECTIONS, "labels": ["cls1", "cls2", "cls7"],
                                                "framesWithADetection": 2}


def test_replay_format_check_refuses_a_call_without_a_file():
    run = subprocess.run([_rerun_python(), str(SCRIPT)], env=_env(), capture_output=True, text=True)
    assert run.returncode == 2 and "usage" in run.stderr

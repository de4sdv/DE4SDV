"""Tests of the committed replay scene file (INC-HMI-001 slice 10b, the replay of score_run1).

The scene file is the translation of score_run1's one recorded frame. These tests regenerate it from the committed
real samples (the lead's ruling L23: numeric values extracted from the recording, its SHA-256 and frame ids in the
frames file's header fields; the run's homography and interface log, copied unchanged) and check that it loads in
the scene form. The values pinned by hand come from the recording as the format check read it: the fused pair, the
labels, the path strip's first point, and the capture time of camera line 2 of the interface log.

The score_calib_steer scene file is regenerated from a reduced real sample of the run's frames file: its two selected
frames only, of each the values that the translation reads, with the capture times that the join gave them.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = HERE.parent
sys.path.insert(0, str(FOLDER))

import scene_form  # noqa: E402
import translate_frames as tf  # noqa: E402

FIXTURES = HERE / "fixtures"
SCENE_FILE = FOLDER / "scenes" / "replay-20261119-score-run1.json"
FRAMES = FIXTURES / "score-run1-frames.json"
HOMOGRAPHY = FIXTURES / "score-run1-H.yaml"
INTERFACE = FIXTURES / "score-run1-score_interface.jsonl"
#: score_run1's recording (session incoming_20261119T174606Z) and its homography as camera_calibration.json names it.
RECORDING_SHA256 = "c43b00da4fb63af69d6e9d9f8f0482bda4d36bffbde985da739e4b9638faadaa"
HOMOGRAPHY_SHA256 = "89e291df9711abf801b56a1b489b629b7c3ae8fed6b6f8e0e9208869633d4fe2"
REVISION = "014e0e7a56ee8e597c2cab8175233f74edd9b856\n"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scene_file() -> dict:
    assert SCENE_FILE.is_file(), f"the replay scene file is missing: {SCENE_FILE}"
    return scene_form.load(SCENE_FILE)


def test_replay_scene_files_samples_name_their_sources():
    frames = json.loads(FRAMES.read_text(encoding="utf-8"))
    assert (frames["recording"]["sha256"], frames["frameIds"]) == (RECORDING_SHA256, [2])
    assert _sha256(HOMOGRAPHY) == HOMOGRAPHY_SHA256
    assert all(path.stat().st_size < 50_000 for path in (FRAMES, HOMOGRAPHY, INTERFACE))


def test_replay_scene_files_hold_the_two_runs_of_the_simulated_camera_only():
    # p10_1-full is out of the replay: its homography is not the simulated camera's (the lead's ruling L22).
    assert sorted(path.name for path in (FOLDER / "scenes").glob("*.json")) == [
        "replay-20261119-score-calib-steer.json", "replay-20261119-score-run1.json"]


def test_replay_scene_files_regenerate_from_the_samples():
    files = {name: {"file": path.name, "sha256": _sha256(path)}
             for name, path in (("frames", FRAMES), ("homography", HOMOGRAPHY), ("interface", INTERFACE))}
    document = tf.translate(json.loads(FRAMES.read_text(encoding="utf-8")), HOMOGRAPHY.read_text(encoding="utf-8"),
                            INTERFACE.read_text(encoding="utf-8"), REVISION, "incoming_20261119T174606Z",
                            "score_run1", files)
    assert SCENE_FILE.is_file(), f"the replay scene file is missing: {SCENE_FILE}"
    assert scene_form.dump(document) == SCENE_FILE.read_text(encoding="utf-8")


def test_replay_scene_files_carry_the_recorded_frame_as_given():
    document = _scene_file()
    [scene] = document["scenes"]
    message = scene["message"]
    assert scene["sceneId"] == "score-run1-frame2"
    assert message["captureTime"] == 497.29575379782909
    assert (message["actedOnObjectDistance"], message["actedOnObjectSpeed"]) == (135.27342224121094,
                                                                                  -0.044007558375597)
    assert message["pathPoints"][0] == {"ahead": 5.7769927978515625, "left": -0.04126681759953499}
    assert len(message["pathPoints"]) == 30
    assert {item["level"] for item in message["sceneObjects"]} <= {1, 3}
    assert document["source"]["detail"]["recording"]["sha256"] == RECORDING_SHA256


CALIB_FILE = FOLDER / "scenes" / "replay-20261119-score-calib-steer.json"
#: score_calib_steer's recording and interface log (session incoming_20261119T174606Z), and the issue times of its
#: first and last command as the log gives them.
CALIB_RECORDING_SHA256 = "48dc9312331d5cdeab6557c669fb675735bfde5a3d02779c9f95877384a078b7"
CALIB_INTERFACE_SHA256 = "8eb6af3755c215573ec41a43321355870b9677f6e61dbe881d058e8ebd4fc27c"
CALIB_FIRST_TIME, CALIB_LAST_TIME = 373.3673430266863, 428.26734384476003


def test_replay_scene_files_carry_the_calib_steer_run_by_the_declared_rule():
    assert CALIB_FILE.is_file(), f"the replay scene file is missing: {CALIB_FILE}"
    document = scene_form.load(CALIB_FILE)
    detail = document["source"]["detail"]
    assert (detail["recording"]["sha256"], detail["captureTimeJoin"]["sha256"], detail["recordingFrames"]) == (
        CALIB_RECORDING_SHA256, CALIB_INTERFACE_SHA256, 541)
    assert detail["homography"]["sha256"] == HOMOGRAPHY_SHA256
    scenes = document["scenes"]
    assert 1 <= len(scenes) <= 6
    assert [scene["sceneId"] for scene in scenes] == [f"score-calib-steer-frame{f}" for f in detail["frameIds"]]
    assert all(2 <= f <= 542 for f in detail["frameIds"])
    assert all(CALIB_FIRST_TIME <= scene["message"]["captureTime"] <= CALIB_LAST_TIME for scene in scenes)


CALIB_SAMPLE = FIXTURES / "score-calib-steer-frames.json"
#: The frames file of all 541 extracted frames that the sample is cut from. It is kept outside the repository, as the
#: evidence of the frame selection.
CALIB_FRAMES_FILE = ("calib_steer-frames-f26ad29b.json",
                     "4619638d6d72446e8ce0ee88b95eb5c16438738fc2425831ecd058e290cfdd42")
#: Of each entity, the values that the translation reads; of the raw image, its size only.
CALIB_READ = {"/bev/filtered_path": {"LineStrips2D:strips"}, "/fusion/cipo/distance_m": {"Scalars:scalars"},
              "/fusion/cipo/velocity_ms": {"Scalars:scalars"}, "/fusion/lateral/cte_m": {"Scalars:scalars"},
              "/images/cropped/auto_speed_detections": {"Boxes2D:centers", "Boxes2D:half_sizes", "Boxes2D:labels"},
              "/images/cropped/auto_steer_waypoints": {"Points2D:positions"}, "/images/raw": {"Image:format"},
              "/inference/auto_steer/num_waypoints": {"Scalars:scalars"}}


def _calib_sample() -> dict:
    assert CALIB_SAMPLE.is_file(), f"the reduced real sample is missing: {CALIB_SAMPLE}"
    return json.loads(CALIB_SAMPLE.read_text(encoding="utf-8"))


def test_replay_scene_files_calib_steer_sample_names_its_sources():
    sample = _calib_sample()
    assert CALIB_SAMPLE.stat().st_size < 50_000
    assert sample["recording"]["sha256"] == CALIB_RECORDING_SHA256
    assert (sample["reducedFrom"]["file"], sample["reducedFrom"]["sha256"]) == CALIB_FRAMES_FILE
    assert sample["reducedFrom"]["frames"] == 541
    assert sample["frameIds"] == [frame["frame"] for frame in sample["frames"]] == [2, 275]
    assert sample["captureTimeJoin"]["sha256"] == CALIB_INTERFACE_SHA256
    for frame in sample["frames"]:
        assert all(set(values) <= CALIB_READ[path] for path, values in frame["entities"].items())
        assert set(frame["entities"]["/images/raw"]["Image:format"]) == {"height", "width"}


def test_replay_scene_files_regenerate_the_calib_steer_file_from_its_sample():
    sample = _calib_sample()
    homography = {"file": HOMOGRAPHY.name, "sha256": _sha256(HOMOGRAPHY)}
    document = tf.translate_sample(sample, HOMOGRAPHY.read_text(encoding="utf-8"), REVISION,
                                   "incoming_20261119T174606Z", "score_calib_steer", homography)
    assert scene_form.dump(document) == CALIB_FILE.read_text(encoding="utf-8")

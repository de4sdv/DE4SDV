"""Tests of the committed replay scene file (INC-HMI-001 slice 10b, the replay of score_run1).

The scene file is the translation of score_run1's one recorded frame. These tests regenerate it from the committed
real samples (the lead's ruling L23: numeric values extracted from the recording, its SHA-256 and frame ids in the
frames file's header fields; the run's homography and interface log, copied unchanged) and check that it loads in
the scene form. The values pinned by hand come from the recording as the format check read it: the fused pair, the
labels, the path strip's first point, and the capture time of camera line 2 of the interface log.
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


def test_replay_scene_files_hold_only_the_score_run1_replay():
    assert sorted(path.name for path in (FOLDER / "scenes").glob("*.json")) == ["replay-20261119-score-run1.json"]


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

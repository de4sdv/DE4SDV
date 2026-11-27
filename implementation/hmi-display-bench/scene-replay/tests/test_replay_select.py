"""Tests of the replay's frame selection and of the scene file of one run (INC-HMI-001 slice 10b).

The selection is a rule declared in select_frames.py before any frame is looked at (the lead's ruling L25). The run
tests build a hand-made frames file and interface log and check the translated document against the scene form.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import scene_form  # noqa: E402
import select_frames  # noqa: E402
import translate_frames as tf  # noqa: E402

SCENE_FORM = HERE.parent.parent / "scene-form"
H_TEXT = """%YAML:1.0
---
H: !!opencv-matrix
   rows: 3
   cols: 3
   dt: d
   data: [ 0.0, -0.5, 250.0, -3.125e-02, 0.0, 32.0, 0.0, 0.0, 1.0 ]
"""


def _message(acted_on: bool, levels: list[int]) -> dict:
    out = {"captureTime": 1.0, "lanePoints": [], "pathPoints": [],
           "sceneObjects": [{"objectPosition": {"ahead": 10.0, "left": 0.0}, "level": lvl} for lvl in levels]}
    if acted_on:
        out.update(actedOnObjectDistance=20.0, actedOnObjectSpeed=-1.0)
    return out


def _frames(selected: list[tuple[int, dict]]) -> list[int]:
    return [frame for frame, _ in selected]


def test_replay_select_takes_one_frame_per_declared_item_in_frame_order():
    candidates = [(9, _message(False, [1, 1, 1])), (2, _message(False, [1])), (4, _message(True, [1])),
                  (6, _message(True, [2])), (7, _message(True, [])), (8, _message(True, [1, 1, 1]))]
    # acted-on first: 4; most objects: 8 and 9 tie at three, the lower id 8; level 2 first: 6; without acted-on
    # first: 2; without an object first: 7.
    assert _frames(select_frames.select(candidates)) == [2, 4, 6, 7, 8]


def test_replay_select_takes_a_frame_that_several_items_pick_once():
    assert _frames(select_frames.select([(5, _message(True, [2])), (3, _message(True, [2]))])) == [3]


def test_replay_select_takes_no_frame_from_no_candidate():
    assert select_frames.select([]) == []


def _entities(distance: float | None, cte: float) -> dict:
    entities = {
        tf.CTE: {"Scalars:scalars": [cte]},
        tf.PATH: {"LineStrips2D:strips": [[[0.5, -10.0], [-0.25, -20.0]]]},
        tf.RAW: {"Image:format": {"width": 2048, "height": 1024}},
        tf.BOXES: {"Boxes2D:centers": [[512.0, 220.0]], "Boxes2D:half_sizes": [[8.0, 20.0]],
                   "Boxes2D:labels": ["cls2"]},
    }
    if distance is not None:
        entities[tf.DISTANCE] = {"Scalars:scalars": [distance]}
        entities[tf.SPEED] = {"Scalars:scalars": [-0.5]}
    return entities


FRAMES = {
    "extractor": {"script": "extract_rerun_frames.py", "rerunSdkVersion": "0.34.1"},
    "recording": {"file": "visionpilot.rrd", "bytes": 10, "sha256": "ab" * 32},
    "frameIds": [2, 3, 4],
    "frames": [{"frame": 2, "entities": _entities(42.0, 0.0)}, {"frame": 3, "entities": _entities(None, -0.1)},
               {"frame": 4, "entities": _entities(150.0, -0.1)}],
}
INTERFACE = "\n".join(json.dumps(line) for line in [
    {"kind": "start"}, {"kind": "pass.camera_image", "sim_s": 10.0}, {"kind": "pass.camera_image", "sim_s": 10.25},
    {"kind": "out.driving_command", "issueTime_sim_s": 10.25}, {"kind": "pass.camera_image", "sim_s": 10.5},
    {"kind": "out.driving_command", "issueTime_sim_s": 10.5}, {"kind": "pass.camera_image", "sim_s": 10.75},
    {"kind": "out.driving_command", "issueTime_sim_s": 10.75}]) + "\n"
FILES = {name: {"file": name, "sha256": "cd" * 32} for name in ("frames", "homography", "interface")}


def _document() -> dict:
    return tf.translate(FRAMES, H_TEXT, INTERFACE, "014e0e7a56ee8e597c2cab8175233f74edd9b856\n",
                        "incoming_20261119T174606Z", "score_run1", FILES)


def test_replay_select_skips_a_frame_without_a_fused_value_and_writes_the_form():
    document = _document()
    assert [scene.get("sceneId") for scene in document.get("scenes", [])] == ["score-run1-frame2",
                                                                             "score-run1-frame4"]
    assert [scene["message"]["captureTime"] for scene in document["scenes"]] == [10.25, 10.75]
    scene_form.validate(document)


def test_replay_select_records_the_run_in_the_source_detail():
    source = _document().get("source", {})
    detail = source.get("detail", {})
    assert source.get("kind") == "recorded-run-replay"
    assert (detail.get("frameIds"), detail.get("recordingFrames"), detail.get("candidateRevision"),
            detail.get("session"), detail.get("run")) == (
        [2, 4], 3, "014e0e7a56ee8e597c2cab8175233f74edd9b856", "incoming_20261119T174606Z", "score_run1")
    assert detail.get("pathDecisions", {}).get("2", "").startswith("left out")
    assert detail.get("pathDecisions", {}).get("4", "").startswith("taken")


def test_replay_select_refuses_the_run_and_writes_no_file_on_a_broken_join(tmp_path):
    frames = tmp_path / "frames.json"
    frames.write_text(json.dumps(FRAMES), encoding="utf-8")
    homography = tmp_path / "H.yaml"
    homography.write_text(H_TEXT, encoding="utf-8")
    interface = tmp_path / "score_interface.jsonl"
    interface.write_text(INTERFACE.replace('"issueTime_sim_s": 10.5', '"issueTime_sim_s": 10.4'), encoding="utf-8")
    revision = tmp_path / "upstream_revision.txt"
    revision.write_text("014e0e7a56ee8e597c2cab8175233f74edd9b856\n", encoding="utf-8")
    out = tmp_path / "scenes.json"
    run = subprocess.run([sys.executable, str(HERE.parent / "translate_frames.py"), "--frames", str(frames),
                          "--homography", str(homography), "--interface", str(interface), "--revision",
                          str(revision), "--session", "s", "--run", "r", "--out", str(out)],
                         capture_output=True, text=True,
                         env={**{k: v for k, v in os.environ.items() if not k.startswith("PYTHON")},
                              "PYTHONPATH": str(SCENE_FORM)})
    assert (run.returncode, out.exists()) == (1, False)
    assert "refused" in run.stderr


def test_replay_select_gives_scene_ids_of_the_form():
    assert tf.scene_id("score_run1", 2) == "score-run1-frame2"
    assert scene_form.SCENE_ID.fullmatch(tf.scene_id("score_calib_steer", 137))

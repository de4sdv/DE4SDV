"""Tests of the replay's capture time join (INC-HMI-001 slice 10b; the lead's ruling L8, corrected).

The join gives each recorded frame the capture time of its pass, by count and code order, from the candidate-side
interface log, and refuses the whole run on any break. It is a time join only: no scene content comes from the log.
The real sample is score_run1's own log, copied unchanged (fixtures/score-run1-score_interface.jsonl, SHA-256 pinned
below); each break is made from it by one change.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import translate_frames as tf  # noqa: E402

SAMPLE = Path(__file__).resolve().parent / "fixtures" / "score-run1-score_interface.jsonl"
#: The SHA-256 of score_run1's score_side/run/score/score_interface.jsonl (session incoming_20261119T174606Z).
SAMPLE_SHA256 = "52f5df61223ecc2f61f0ac0c7c3481b76b3ac3864c8411d9aa5f544acb3a3ffe"
#: Camera line 2's sim_s in the sample, as written there; command 1's issueTime_sim_s is 497.2957537978291.
SECOND_CAMERA_SIM_S = 497.29575379782909


def _text() -> str:
    assert SAMPLE.is_file(), f"the real sample is missing: {SAMPLE}"
    data = SAMPLE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == SAMPLE_SHA256, "the real sample is not score_run1's log"
    return data.decode("utf-8")


def _lines() -> list[str]:
    return _text().split("\n")[:-1]


def _join(text: str, frames: list[int]) -> dict:
    return tf.capture_times(frames, tf.interface_lines(text))


def _kinds(lines: list[str]) -> list[str]:
    return [json.loads(line)["kind"] for line in lines]


def test_replay_capture_time_joins_the_real_sample():
    assert _join(_text(), [2]) == {2: SECOND_CAMERA_SIM_S}
    assert SECOND_CAMERA_SIM_S == 497.2957537978291


def test_replay_capture_time_joins_each_frame_to_its_own_camera_line():
    lines = [json.dumps({"kind": "pass.camera_image", "frame": 10 + i, "sim_s": 100.0 + i * 0.25}) for i in range(3)]
    commands = [json.dumps({"kind": "out.driving_command", "issueTime_sim_s": 100.0 + i * 0.25}) for i in (1, 2)]
    text = "\n".join([lines[0], lines[1], commands[0], lines[2], commands[1]]) + "\n"
    assert _join(text, [2, 3]) == {2: 100.25, 3: 100.5}


def test_replay_capture_time_reads_complete_lines_only():
    assert _join(_text() + '{"kind":"pass.camera_image","frame":21915', [2]) == {2: SECOND_CAMERA_SIM_S}


def test_replay_capture_time_refuses_a_camera_count_that_is_not_commands_plus_one():
    lines = _lines()
    first_camera = _kinds(lines).index("pass.camera_image")
    with pytest.raises(tf.TranslationError):
        _join("\n".join(lines[:first_camera] + lines[first_camera + 1:]) + "\n", [2])


def test_replay_capture_time_refuses_a_run_whose_first_line_is_a_command():
    lines = _lines()
    kinds = _kinds(lines)
    command = kinds.index("out.driving_command")
    first_camera = kinds.index("pass.camera_image")
    rest = [line for i, line in enumerate(lines[first_camera:], first_camera) if i != command]
    moved = lines[:first_camera] + [lines[command]] + rest
    assert _kinds(moved).count("pass.camera_image") == 2, "the change must keep the counts"
    with pytest.raises(tf.TranslationError):
        _join("\n".join(moved) + "\n", [2])


def test_replay_capture_time_refuses_a_command_not_equal_to_the_next_camera_line():
    lines = _lines()
    camera_rows = [i for i, kind in enumerate(_kinds(lines)) if kind == "pass.camera_image"]
    second = json.loads(lines[camera_rows[1]])
    second["sim_s"] = math.nextafter(second["sim_s"], math.inf)
    lines[camera_rows[1]] = json.dumps(second)
    with pytest.raises(tf.TranslationError):
        _join("\n".join(lines) + "\n", [2])


@pytest.mark.parametrize("frames", [[3], [2, 3], [], [1]])
def test_replay_capture_time_refuses_frames_that_are_not_2_to_commands_plus_one(frames):
    with pytest.raises(tf.TranslationError):
        _join(_text(), frames)

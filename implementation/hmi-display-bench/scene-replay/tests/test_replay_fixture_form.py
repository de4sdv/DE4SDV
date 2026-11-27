"""Tests of the committed frames fixtures' text form (INC-HMI-001 slice 10b, the replay).

Each frames fixture is a real sample of a writer's output: score_run1's is the extractor's output
(`extract_rerun_frames.py`), score_calib_steer's the reduced sample of its run's frames file. Both writers write
`json.dumps(document, indent=1, sort_keys=True)` and one newline, so a committed fixture holds that exact text and
no other, byte for byte.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FRAMES_FILES = sorted(FIXTURES.glob("*-frames.json"))


def test_replay_fixture_form_the_glob_finds_both_frames_fixtures():
    # An empty or partial glob would leave the parametrized test below with a skip or fewer cases and rc 0.
    assert [path.name for path in FRAMES_FILES] == ["score-calib-steer-frames.json", "score-run1-frames.json"]


@pytest.mark.parametrize("path", FRAMES_FILES, ids=[path.name for path in FRAMES_FILES])
def test_replay_fixture_form_frames_files_are_in_their_writers_exact_form(path: Path):
    text = path.read_text(encoding="utf-8")
    written = json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"
    assert text == written, f"{path.name} is not in its writer's exact form (indent 1, sorted keys, one newline)"

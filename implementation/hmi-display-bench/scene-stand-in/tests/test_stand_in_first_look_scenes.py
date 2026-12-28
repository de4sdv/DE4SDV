"""Tests of the six scripted stand-in scenes of the HMI display's first look (INC-HMI-001 slice 10b).

The scenes are scripted: no perception of the driving candidate, not the simulator's record of a scene and not
representative of a run. The expected values are the table of ../README.md, written here as literals, so that a
change of the generator's table shows. Each test reads the scene file with the plain json module, except the one
that loads it through the form, so that a fault fails the test named for it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import scene_form

FOLDER = Path(__file__).resolve().parents[1]
SCENE_FILE = FOLDER / "scenes" / "first-look-stand-in.json"
GENERATOR = FOLDER / "make_first_look_scenes.py"
SCENE_IDS = ["own-lane-near", "own-lane-mid", "own-lane-far", "cut-in-adjacent-lane", "closest-at-the-limit",
             "no-object"]
#: One scene per 0.1 s of simulation time; the times are scripted and have no timing meaning.
CAPTURE_TIMES = [100.0, 100.1, 100.2, 100.3, 100.4, 100.5]
SOURCE_DETAIL = {
    "what": "scripted stand-in scenes for the first look",
    "not": "not a perception of the driving candidate and not the simulator's record of a scene",
    "times": "scripted simulation seconds; no timing meaning",
}


def _text() -> str:
    assert SCENE_FILE.is_file(), f"the stand-in scene file is missing: {SCENE_FILE}"
    return SCENE_FILE.read_text(encoding="utf-8")


def _document() -> dict:
    return json.loads(_text())


# ----- the file, its ids, its times and its source -----


def test_stand_in_file_loads_through_the_scene_form() -> None:
    assert SCENE_FILE.is_file(), f"the stand-in scene file is missing: {SCENE_FILE}"
    document = scene_form.load(SCENE_FILE)
    assert len(document["scenes"]) == 6


def test_stand_in_file_holds_the_six_scene_ids_in_order() -> None:
    assert [scene["sceneId"] for scene in _document()["scenes"]] == SCENE_IDS


def test_stand_in_capture_times_step_by_a_tenth_of_a_second_from_100_s() -> None:
    times = [scene["message"]["captureTime"] for scene in _document()["scenes"]]
    assert len(times) == 6, f"six capture times expected, got {times}"
    for index, capture_time in enumerate(times):
        assert abs(capture_time - (100.0 + 0.1 * index)) < 1e-9, f"scene {index}: captureTime {capture_time!r}"
    assert times == CAPTURE_TIMES


def test_stand_in_file_writes_each_capture_time_as_its_decimal() -> None:
    text = _text()
    for capture_time in ("100.0", "100.1", "100.2", "100.3", "100.4", "100.5"):
        assert text.count(f'"captureTime": {capture_time},\n') == 1, f"captureTime {capture_time} not written once"


def test_stand_in_source_is_a_scripted_stand_in_and_says_so() -> None:
    source = _document()["source"]
    assert source["kind"] == "scripted-stand-in"
    assert source["detail"] == SOURCE_DETAIL


# ----- the object that the system acts on -----

#: (actedOnObjectDistance in m, actedOnObjectSpeed in m/s, negative while it approaches), or None for no pair.
ACTED_ON = {
    "own-lane-near": (18.4, -2.6),
    "own-lane-mid": (46.7, 1.3),
    "own-lane-far": (97.2, -0.08),
    "cut-in-adjacent-lane": (22.3, -4.1),
    "closest-at-the-limit": None,
    "no-object": None,
}


def _scenes() -> dict[str, dict]:
    return {scene["sceneId"]: scene["message"] for scene in _document()["scenes"]}


def _acted_on(message: dict) -> tuple[float, float] | None:
    if "actedOnObjectDistance" not in message and "actedOnObjectSpeed" not in message:
        return None
    return message.get("actedOnObjectDistance"), message.get("actedOnObjectSpeed")


def test_stand_in_acted_on_pair_is_the_tables_in_the_first_four_scenes_and_absent_in_the_last_two() -> None:
    assert {scene_id: _acted_on(message) for scene_id, message in _scenes().items()} == ACTED_ON


# ----- the scene objects -----

#: Each scene's objects as (ahead in m, left in m, level): level 1 the same lane, 2 the adjacent lane.
SCENE_OBJECTS = {
    "own-lane-near": [(18.4, 0.2, 1), (35.0, 3.5, 2)],
    "own-lane-mid": [(46.7, -0.3, 1), (70.0, -3.4, 2), (60.0, -7.0, 3)],
    "own-lane-far": [(97.2, 0.4, 1), (120.0, 3.6, 2)],
    "cut-in-adjacent-lane": [(55.0, 0.0, 1), (22.3, 2.1, 2)],
    "closest-at-the-limit": [(150.0, 0.0, 1)],
    "no-object": [],
}
#: The scene view's default ranges (lane A): ahead 0 m to 160 m, left -12 m to +12 m.
AHEAD_RANGE_M = (0.0, 160.0)
LEFT_RANGE_M = (-12.0, 12.0)


def _objects(message: dict) -> list[tuple[float, float, int]]:
    return [(item["objectPosition"]["ahead"], item["objectPosition"]["left"], item["level"])
            for item in message["sceneObjects"]]


def _aheads(message: dict, level: int) -> list[float]:
    return [ahead for ahead, _, item_level in _objects(message) if item_level == level]


def test_stand_in_scene_objects_are_the_tables() -> None:
    assert {scene_id: _objects(message) for scene_id, message in _scenes().items()} == SCENE_OBJECTS


def test_stand_in_closest_at_the_limit_holds_one_level_1_object_at_150_m_and_no_acted_on_pair() -> None:
    message = _scenes()["closest-at-the-limit"]
    assert "actedOnObjectDistance" not in message and "actedOnObjectSpeed" not in message
    objects = _objects(message)
    assert len(objects) == 1, f"one object expected, got {objects}"
    ahead, left, level = objects[0]
    # hmi_display_needs_requirements.sysml, termsHmiDisplayRequirements: a scene whose closest object lies at 150 m or more, the fixed
    # distance of 150 m included, has no object that the system acts on.
    assert ahead >= 150.0, f"the closest object lies at {ahead} m, below 150 m: the system would act on it"
    assert (ahead, left, level) == (150.0, 0.0, 1)


def test_stand_in_no_object_scene_holds_no_object() -> None:
    assert _objects(_scenes()["no-object"]) == []


def test_stand_in_cut_in_acted_on_distance_is_its_level_2_object_nearer_than_its_level_1_object() -> None:
    message = _scenes()["cut-in-adjacent-lane"]
    level_1, level_2 = _aheads(message, 1), _aheads(message, 2)
    assert len(level_1) == 1 and len(level_2) == 1, f"one object of each level expected: {_objects(message)}"
    # hmi_display_needs_requirements.sysml, REQ-HMI-002 rationale: the nearest detection of the first level, or of the second when
    # that one is nearer, a cut-in.
    assert level_2[0] < level_1[0], f"the level-2 object at {level_2[0]} m is not nearer than {level_1[0]} m"
    assert message.get("actedOnObjectDistance") == level_2[0]


def test_stand_in_level_2_objects_lie_farther_than_the_level_1_object_in_the_other_acted_on_scenes() -> None:
    scenes = _scenes()
    for scene_id in ("own-lane-near", "own-lane-mid", "own-lane-far"):
        level_1, level_2 = _aheads(scenes[scene_id], 1), _aheads(scenes[scene_id], 2)
        assert len(level_1) == 1 and level_2, f"{scene_id}: one level-1 and a level-2 object expected"
        assert min(level_2) > level_1[0], f"{scene_id}: a level-2 object lies nearer than the level-1 object"


def test_stand_in_objects_lie_inside_the_scene_views_default_ranges() -> None:
    for scene_id, message in _scenes().items():
        for ahead, left, _ in _objects(message):
            assert AHEAD_RANGE_M[0] <= ahead <= AHEAD_RANGE_M[1], f"{scene_id}: ahead {ahead} m outside the range"
            assert LEFT_RANGE_M[0] <= left <= LEFT_RANGE_M[1], f"{scene_id}: left {left} m outside the range"


# ----- the lane points and the path points -----

#: Lane points along the lane centre, at left 0 m, for ahead 5 m, 15 m, ..., 155 m (16 points), as the driving
#: candidate's lane points are its lane waypoints down the middle of its lane (LEAD-REVIEW L78, L100).
LANE_POINTS = [(5.0 + 10.0 * index, 0.0) for index in range(16)]
#: Path points at left 0 m for ahead 2 m, 4 m, ..., 100 m (50 points).
PATH_POINTS = [(2.0 * (index + 1), 0.0) for index in range(50)]


def _points(message: dict, key: str) -> list[tuple[float, float]]:
    return [(point["ahead"], point["left"]) for point in message[key]]


def test_stand_in_every_scene_has_the_16_lane_centre_points_in_their_order() -> None:
    for scene_id, message in _scenes().items():
        points = _points(message, "lanePoints")
        assert len(points) == 16, f"{scene_id}: {len(points)} lane points, not 16"
        assert points == LANE_POINTS, f"{scene_id}: the lane points differ from the table"


def test_stand_in_lane_points_run_along_the_lane_centre_at_the_path_points_left() -> None:
    for scene_id, message in _scenes().items():
        lefts = {left for _, left in _points(message, "lanePoints")}
        assert lefts == {0.0}, f"{scene_id}: lane points off the lane centre: {sorted(lefts)}"
        aheads = [ahead for ahead, _ in _points(message, "lanePoints")]
        assert aheads == sorted(set(aheads)), f"{scene_id}: lane points not one per distance, in increasing order"


def test_stand_in_every_scene_has_the_50_path_points_in_their_order() -> None:
    for scene_id, message in _scenes().items():
        points = _points(message, "pathPoints")
        assert len(points) == 50, f"{scene_id}: {len(points)} path points, not 50"
        assert points == PATH_POINTS, f"{scene_id}: the path points differ from the table"


def test_stand_in_file_writes_the_points_as_decimals() -> None:
    text = _text()
    assert text.count('"ahead": 155.0,\n') == 6, "the farthest lane point is not written as 155.0"
    assert text.count('"ahead": 100.0,\n') == 6, "the farthest path point is not written as 100.0"


# ----- the generator's check of the committed file -----


def _generator(*args: str) -> subprocess.CompletedProcess:
    assert GENERATOR.is_file(), f"the generator is missing: {GENERATOR}"
    return subprocess.run([sys.executable, "-B", str(GENERATOR), *args], capture_output=True, text=True, timeout=120)


def test_stand_in_generator_check_passes_on_the_committed_file() -> None:
    before = _text().encode("utf-8")
    proc = _generator("--check")
    assert proc.returncode == 0, f"--check refused the committed file: {proc.stdout}{proc.stderr}"
    assert SCENE_FILE.read_bytes() == before, "--check changed the committed file"


def test_stand_in_generator_check_fails_on_a_copy_with_one_byte_changed(tmp_path: Path) -> None:
    original = _text().encode("utf-8")
    marker = b'"captureTime": 100.3,'
    assert original.count(marker) == 1, "the marker of the changed byte is not in the file once"
    changed = original.replace(marker, b'"captureTime": 100.4,')
    assert len(changed) == len(original) and sum(x != y for x, y in zip(original, changed)) == 1
    copy = tmp_path / "first-look-stand-in.json"
    copy.write_bytes(changed)
    proc = _generator("--check", "--out", str(copy))
    assert proc.returncode == 1, f"--check gave rc {proc.returncode} on a changed copy: {proc.stdout}{proc.stderr}"
    assert copy.read_bytes() == changed, "--check wrote the copy"

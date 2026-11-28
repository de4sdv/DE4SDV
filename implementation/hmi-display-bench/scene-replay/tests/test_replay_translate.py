"""Tests of the translation of the candidate's logged values into DisplaySceneMessage (INC-HMI-001 slice 10b).

Pure Python, so they run in CI. The expected values are written here by hand: the homography is chosen so that every
value is exact in float32 (H_resized = [[0, -1, 250], [-0.0625, 0, 32], [0, 0, 1]] for a 2048 x 1024 raw frame, so
ahead = 250 - v and left = 32 - u / 16), and the float32 rows were worked out by hand from the two formulas, never by
the code under test. Each test names the candidate's code it pins in translate_frames.py's docstrings.
"""

from __future__ import annotations

import math
import struct
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import translate_frames as tf  # noqa: E402

H_TEXT = """%YAML:1.0
---
H: !!opencv-matrix
   rows: 3
   cols: 3
   dt: d
   data: [ 0.0, -0.5, 250.0, -3.125e-02, 0.0, 32.0, 0.0, 0.0, 1.0 ]
"""
M = [[0.0, -1.0, 250.0], [-0.0625, 0.0, 32.0], [0.0, 0.0, 1.0]]
RAW_2048 = {"Image:format": {"width": 2048, "height": 1024}}


def _f32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def _fallback_strip() -> list[list[float]]:
    # The logger's samples for an unknown extent, written apart from the code under test (logger.cpp:131-138).
    out = []
    for i in range(30):
        x = _f32(2.0 + _f32(38.0 * _f32(_f32(float(i)) / 29.0)))
        out.append([-0.0, -x])
    return out


def _entities(**extra) -> dict:
    entities = {
        tf.DISTANCE: {"Scalars:scalars": [37.123456789012345]},
        tf.SPEED: {"Scalars:scalars": [-0.044007558375597]},
        tf.CTE: {"Scalars:scalars": [-0.032513394951820374]},
        tf.PATH: {"LineStrips2D:strips": [[[0.5, -10.0], [-0.25, -20.0]]]},
        tf.RAW: RAW_2048,
    }
    entities.update(extra)
    return entities


# ---------------------------------------------------------------- geometry

def test_replay_translate_reads_the_homography_file():
    assert tf.load_homography(H_TEXT) == [[0.0, -0.5, 250.0], [-0.03125, 0.0, 32.0], [0.0, 0.0, 1.0]]


def test_replay_translate_refuses_a_homography_that_is_not_3_by_3_doubles():
    with pytest.raises(tf.TranslationError):
        tf.load_homography(H_TEXT.replace("dt: d", "dt: f"))


def test_replay_translate_crops_the_top_as_the_pipeline_does():
    # 1280 - 1920 / 2 = 320; 1001 - 1000.5 = 0.5 rounds away from zero to 1 (std::lround); never below 0.
    assert [tf.top_crop_2_1(1280, 1920), tf.top_crop_2_1(1001, 2001), tf.top_crop_2_1(500, 1920)] == [320, 1, 0]


def test_replay_translate_computes_h_resized_as_set_h_resized_does():
    h = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]]
    # 1920 x 1280: crop_top 320, sx = sy = 1.875.
    assert tf.homography_resized(h, 1920, 1280) == [[1.875, 3.75, 643.0], [7.5, 9.375, 1606.0],
                                                    [13.125, 15.0, 2569.0]]


def test_replay_translate_projects_a_point_with_the_float_matrix():
    assert tf.homography_px_to_world(tf.load_homography(H_TEXT), 2048, 1024) == M
    assert tf.perspective_transform(M, 520.0, 218.99998474121094) == (31.000015258789062, -0.5)


def test_replay_translate_gives_zero_where_perspective_transform_cannot_divide():
    assert tf.perspective_transform([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 0.0]], 3.0, 4.0) == (0.0, 0.0)


# ---------------------------------------------------------------- lane points

def test_replay_translate_projects_lane_points_with_the_bridges_rows():
    points = [[512.0, 0.0], [520.0, 219.0], [516.0, 227.11111450195312], [600.0, 511.0]]
    entities = _entities(**{tf.WAYPOINTS: {"Points2D:positions": points},
                            tf.NUM_WAYPOINTS: {"Scalars:scalars": [64.0]}})
    # Rows 0, 27, 28 and 63: the bridge's rows are 0, 218.99998474121094, 227.11109924316406, 510.9999694824219.
    # Ahead 250 is beyond 80 m and ahead -260.99997 is below -1 m, so the bridge drops both.
    assert tf.lane_points(entities, M) == [{"ahead": 31.000015258789062, "left": -0.5},
                                           {"ahead": 22.888900756835938, "left": -0.25}]


def test_replay_translate_keeps_lane_points_inside_the_bridges_range_only():
    kept = [tf.keep_lane_point(x, 0.0) for x in (-1.0, -1.0000001, 80.0, 80.00001, math.nan, math.inf)]
    assert kept == [True, False, True, False, False, False]


def test_replay_translate_refuses_a_row_that_no_autosteer_point_has():
    entities = _entities(**{tf.WAYPOINTS: {"Points2D:positions": [[512.0, 218.99998474121094]]},
                            tf.NUM_WAYPOINTS: {"Scalars:scalars": [64.0]}})
    with pytest.raises(tf.TranslationError):
        tf.lane_points(entities, M)


# ---------------------------------------------------------------- the path

def test_replay_translate_inverts_the_path_strip():
    paths, _ = tf.path_points(3, _entities())
    assert paths == [{"ahead": 10.0, "left": -0.5}, {"ahead": 20.0, "left": 0.25}]


def test_replay_translate_leaves_out_the_zero_fallback_strip():
    paths, decision = tf.path_points(3, _entities(**{tf.PATH: {"LineStrips2D:strips": [_fallback_strip()]}}))
    assert (paths, decision.startswith("left out")) == ([], True)


def test_replay_translate_needs_a_nonzero_filtered_cte_on_the_first_update():
    taken, _ = tf.path_points(2, _entities())
    left_out, decision = tf.path_points(2, _entities(**{tf.CTE: {"Scalars:scalars": [0.0]}}))
    assert (len(taken), left_out, decision.startswith("left out")) == (2, [], True)


# ---------------------------------------------------------------- objects

def _boxes(centers, halves, labels) -> dict:
    return {tf.BOXES: {"Boxes2D:centers": centers, "Boxes2D:half_sizes": halves, "Boxes2D:labels": labels}}


def test_replay_translate_places_an_object_at_its_bottom_middle():
    # Bottom edge v = 220 + 20 = 240, middle u = 512: ahead 250 - 240 = 10, left 32 - 512 / 16 = 0.
    objects = tf.scene_objects(_boxes([[512.0, 220.0]], [[8.0, 20.0]], ["cls1"]), M)
    assert objects == [{"objectPosition": {"ahead": 10.0, "left": 0.0}, "level": 1}]


def test_replay_translate_drops_an_object_that_the_panel_cannot_place():
    # Bottom rows 60 (ahead 190 > 158), 255 (ahead -5 < -2) and 120 (ahead 130, kept).
    objects = tf.scene_objects(_boxes([[512.0, 40.0], [512.0, 240.0], [512.0, 100.0]],
                                      [[8.0, 20.0], [8.0, 15.0], [8.0, 20.0]], ["cls1", "cls2", "cls7"]), M)
    assert objects == [{"objectPosition": {"ahead": 130.0, "left": 0.0}, "level": 7}]


# The panel's placing range is -2 m to 158 m, kXMax 150 m plus 8 m (occupancy_view.cpp:373 and :529). Each case is a
# box at center (512, row - 20) with half size (8, 20), so its bottom row is `row` and ahead = 250 - row. Every row,
# center and ahead below is a float32 value and 250 - row is exact in binary64, so the code's float arithmetic
# (f32(center + half), then f32((250 - row) * 1.0)) rounds nothing and the bounds see exactly these values; the next
# test shows it with fractions. 252 + 2 ** -16 is the next float32 row after 252, the nearest the code can come below
# -2 m with this matrix.
BOUND_CASES = [
    pytest.param(95.0, 155.0, True, id="ahead-155-kept"),
    pytest.param(92.0, 158.0, True, id="ahead-158-kept"),
    pytest.param(91.5, 158.5, False, id="ahead-158.5-dropped"),
    pytest.param(252.0, -2.0, True, id="ahead-minus-2-kept"),
    pytest.param(252.0000152587890625, -2.0000152587890625, False, id="ahead-just-below-minus-2-dropped"),
]


@pytest.mark.parametrize(("row", "ahead", "kept"), BOUND_CASES)
def test_replay_translate_bound_cases_are_exact_in_float32(row, ahead, kept):
    assert (_f32(row), _f32(row - 20.0), _f32(ahead)) == (row, row - 20.0, ahead)
    assert Fraction(250) - Fraction(row) == Fraction(ahead)


@pytest.mark.parametrize(("row", "ahead", "kept"), BOUND_CASES)
def test_replay_translate_places_an_object_inside_the_panels_bounds_only(row, ahead, kept):
    objects = tf.scene_objects(_boxes([[512.0, row - 20.0]], [[8.0, 20.0]], ["cls1"]), M)
    assert objects == ([{"objectPosition": {"ahead": ahead, "left": 0.0}, "level": 1}] if kept else [])


def test_replay_translate_passes_the_label_number_through_as_level():
    objects = tf.scene_objects(_boxes([[512.0, 220.0], [480.0, 220.0], [544.0, 220.0]], [[8.0, 20.0]] * 3,
                                      ["cls1", "cls2", "cls7"]), M)
    assert [item["level"] for item in objects] == [1, 2, 7]


@pytest.mark.parametrize("label", ["cls", "car", "cls1.5", "1"])
def test_replay_translate_refuses_a_label_without_a_number(label):
    with pytest.raises(tf.TranslationError):
        tf.level(label)


# ---------------------------------------------------------------- the message

def _distance(value: float) -> dict:
    return _entities(**{tf.DISTANCE: {"Scalars:scalars": [value]}})


@pytest.mark.parametrize(("distance", "present"), [(149.99, True), (150.0, False), (150.01, False)])
def test_replay_translate_gives_the_acted_on_pair_below_150_m_only(distance, present):
    out, _ = tf.message(3, _distance(distance), M, 497.25)
    assert ("actedOnObjectDistance" in out, "actedOnObjectSpeed" in out) == (present, present)


def test_replay_translate_rounds_no_value():
    out, _ = tf.message(3, _entities(), M, 497.2957537978291)
    assert (out["captureTime"], out["actedOnObjectDistance"], out["actedOnObjectSpeed"]) == (
        497.2957537978291, 37.123456789012345, -0.044007558375597)


def test_replay_translate_ignores_unused_entities():
    plain, _ = tf.message(3, _entities(), M, 497.25)
    extra, _ = tf.message(3, _entities(**{"/cipo/distance_m": {"Scalars:scalars": [10.0]},
                                          "/vehicle/ego_speed_ms": {"Scalars:scalars": [8.0]},
                                          "/planner/acceleration": {"Scalars:scalars": [1.5]},
                                          "/inference/auto_drive/dist_normalized": {"Scalars:scalars": [0.9]}}),
                          M, 497.25)
    assert extra == plain and plain["actedOnObjectDistance"] == 37.123456789012345


def test_replay_translate_gives_no_message_for_a_frame_without_a_fused_value():
    entities = _entities()
    del entities[tf.SPEED]
    assert tf.message(3, entities, M, 497.25) is None

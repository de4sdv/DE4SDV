"""Translation of the candidate's logged values into the display's scene form (INC-HMI-001 slice 10b): red step.

The skeleton names the interface that the tests drive; every function gives an empty answer. The translation follows
in the next commit.
"""

from __future__ import annotations

DISTANCE = "/fusion/cipo/distance_m"
SPEED = "/fusion/cipo/velocity_ms"
CTE = "/fusion/lateral/cte_m"
PATH = "/bev/filtered_path"
WAYPOINTS = "/images/cropped/auto_steer_waypoints"
NUM_WAYPOINTS = "/inference/auto_steer/num_waypoints"
BOXES = "/images/cropped/auto_speed_detections"
RAW = "/images/raw"


class TranslationError(ValueError):
    """A recording or a run that the translation refuses as a whole."""


def load_homography(text, name="H"):
    return []


def top_crop_2_1(height, width):
    return -1


def homography_resized(h, width, height):
    return []


def homography_px_to_world(h, width, height):
    return []


def perspective_transform(m, u, v):
    return None


def keep_lane_point(x, y):
    return None


def lane_points(entities, m):
    return []


def path_points(frame_id, entities):
    return [], ""


def level(label):
    return 0


def scene_objects(entities, m):
    return []


def message(frame_id, entities, m, capture_time):
    return dict.fromkeys(("captureTime", "lanePoints", "pathPoints", "sceneObjects", "actedOnObjectDistance",
                          "actedOnObjectSpeed")), ""

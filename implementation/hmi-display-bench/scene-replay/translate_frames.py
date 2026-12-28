"""Translation of the candidate's logged values into the display's scene form (INC-HMI-001 slice 10b, the replay).

    python translate_frames.py --frames <frames.json> --homography <H.yaml> --interface <score_interface.jsonl> \
        --revision <upstream_revision.txt> --session <session folder> --run <run folder> --out <scene file>

Pure Python (the standard library and scene_form), so it runs in CI. It reads the frames file that
extract_rerun_frames.py writes, places the candidate's values in DisplaySceneMessage with the candidate's own code
replicated (each function names the file and lines at 014e0e7a it follows), joins each frame to the capture time of its
pass, selects frames by select_frames.py's declared rule and writes the scene file through scene_form.dump. It makes
no estimate: it rounds nothing, fills in nothing and keeps only what the candidate's code computes. ../README.md says
what is used, what is not, and why.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

import scene_form

DISTANCE = "/fusion/cipo/distance_m"
SPEED = "/fusion/cipo/velocity_ms"
CTE = "/fusion/lateral/cte_m"
PATH = "/bev/filtered_path"
WAYPOINTS = "/images/cropped/auto_steer_waypoints"
NUM_WAYPOINTS = "/inference/auto_steer/num_waypoints"
BOXES = "/images/cropped/auto_speed_detections"
RAW = "/images/raw"
SCALARS = "Scalars:scalars"
#: An object that the system acts on lies below 150 m; 150 m itself has none
#: (hmi_display_needs_requirements.sysml, termsHmiDisplayRequirements).
ACTED_ON_LIMIT_M = 150.0
#: The pipeline's first result pass has frame id 2 (inference.cpp:152-159 and :197 at 014e0e7a).
FIRST_RESULT_FRAME = 2
#: FLT_EPSILON, the bound of perspectiveTransform's division (OpenCV 4.6.0, matmul.simd.hpp:1825).
FLT_EPSILON = 1.1920928955078125e-07
#: The networks' input size and AutoSteer's row count (occupancy_bridge.cpp:15-16 and :49).
NET_W, NET_H, STEER_N = 1024, 512, 64
#: The panel's forward range (occupancy_view.cpp:373) and the logger's path samples and fallback extent
#: (logger.cpp:131-132).
PANEL_X_MAX = 150.0
PATH_SAMPLES = 30
LABEL = re.compile(r"cls(-?[0-9]+)")


class TranslationError(ValueError):
    """A recording or a run that the translation refuses as a whole."""


def f32(value: float) -> float:
    """The C++ conversion of a double to float: round to nearest, infinity beyond the range."""
    try:
        return struct.unpack("<f", struct.pack("<f", value))[0]
    except OverflowError:
        return math.copysign(math.inf, value)


# ---------------------------------------------------------------- the candidate's camera geometry

def load_homography(text: str, name: str = "H") -> list[list[float]]:
    """The 3 x 3 matrix `name` of an OpenCV FileStorage YAML file of type d (common/src/utils.cpp:14-27)."""
    match = re.search(rf"^{re.escape(name)}:\s*!!opencv-matrix\s+rows:\s*(\d+)\s+cols:\s*(\d+)\s+dt:\s*(\w)\s+"
                      r"data:\s*\[([^\]]*)\]", text, re.MULTILINE)
    if not match:
        raise TranslationError(f"no opencv-matrix {name!r} in the homography file")
    rows, cols, dtype = int(match.group(1)), int(match.group(2)), match.group(3)
    if (rows, cols, dtype) != (3, 3, "d"):
        raise TranslationError(f"the homography must be 3 x 3 of type d, got {rows} x {cols} of type {dtype}")
    values = [float(item) for item in match.group(4).replace("\n", " ").split(",")]
    if len(values) != 9:
        raise TranslationError(f"the homography holds {len(values)} values, not 9")
    return [values[0:3], values[3:6], values[6:9]]


def top_crop_2_1(height: int, width: int) -> int:
    """compute_top_crop_2_1 (common/include/common/utils.hpp:15-19): std::lround, halves away from zero."""
    value = float(height) - float(width) / 2.0
    rounded = math.floor(abs(value) + 0.5)
    return max(0, int(math.copysign(rounded, value)))


def homography_resized(h: list[list[float]], width: int, height: int) -> list[list[float]]:
    """H_resized = H x T of InferencePipeline::set_H_resized (models/src/inference.cpp:116-137), in double."""
    crop_top = top_crop_2_1(height, width)
    crop_h = float(height) - float(crop_top)
    sx, sy = float(width) / 1024.0, crop_h / 512.0
    t = [[sx, 0.0, 0.0], [0.0, sy, float(crop_top)], [0.0, 0.0, 1.0]]
    return [[(h[i][0] * t[0][j] + h[i][1] * t[1][j]) + h[i][2] * t[2][j] for j in range(3)] for i in range(3)]


def homography_px_to_world(h: list[list[float]], width: int, height: int) -> list[list[float]]:
    """The panel's H_px2world: H_resized converted to CV_32F (visualization/src/occupancy_bridge.cpp:26-30)."""
    return [[f32(value) for value in row] for row in homography_resized(h, width, height)]


def perspective_transform(m: list[list[float]], u: float, v: float) -> tuple[float, float]:
    """cv::perspectiveTransform of one float point (OpenCV 4.6.0, matmul.dispatch.cpp:556-567 takes the matrix as
    double; matmul.simd.hpp:1832-1842 computes in double and stores float, and gives 0, 0 when |w| <= FLT_EPSILON)."""
    x, y = f32(u), f32(v)
    w = x * m[2][0] + y * m[2][1] + m[2][2]
    if abs(w) > FLT_EPSILON:
        w = 1.0 / w
        return f32((x * m[0][0] + y * m[0][1] + m[0][2]) * w), f32((x * m[1][0] + y * m[1][1] + m[1][2]) * w)
    return 0.0, 0.0


# ---------------------------------------------------------------- lane points (the panel's bridge)

def logger_row(index: int, count: int) -> float:
    """The logger's pixel row of AutoSteer point `index` of `count` (logging/src/logger.cpp:82)."""
    return f32(f32(f32(float(index)) / f32(float(max(count - 1, 1)))) * f32(float(NET_H - 1)))


def bridge_row(index: int) -> float:
    """The bridge's pixel row of AutoSteer point `index` (visualization/src/occupancy_bridge.cpp:56-57)."""
    return f32(f32(float(index)) * f32(f32(float(NET_H - 1)) / f32(float(STEER_N - 1))))


def keep_lane_point(x: float, y: float) -> bool:
    """The bridge's filters of a projected lane point (occupancy_bridge.cpp:64-65)."""
    if not (math.isfinite(x) and math.isfinite(y)):
        return False
    return not (x < -1.0 or x > 80.0)


def lane_points(entities: dict, m: list[list[float]]) -> list[dict]:
    """The bridge's lane points of one frame (occupancy_bridge.cpp:48-69) from the logged AutoSteer points.

    The logger keeps the points that the bridge keeps (confidence 0.5, logger.cpp:80 and occupancy_bridge.cpp:54),
    with the same column u (logger.cpp:81, occupancy_bridge.cpp:55). Its row v is the same formula in another float
    order, so each point's index is found from the logged row and the bridge's row is computed from it. World x is
    ahead and world y is left (fusion/include/fusion/lateral_fusion.hpp:14-16)."""
    if WAYPOINTS not in entities:
        return []
    count = entities.get(NUM_WAYPOINTS, {}).get(SCALARS, [None])[0]
    if count != float(STEER_N):
        raise TranslationError(f"the logger's AutoSteer point count is {count!r}, not the bridge's {STEER_N}")
    rows = {logger_row(index, STEER_N): index for index in range(STEER_N)}
    out = []
    for u, v in entities[WAYPOINTS]["Points2D:positions"]:
        if v not in rows:
            raise TranslationError(f"the logged row {v!r} is no row of the logger's {STEER_N} AutoSteer points")
        x, y = perspective_transform(m, u, bridge_row(rows[v]))
        if keep_lane_point(x, y):
            out.append({"ahead": x, "left": y})
    return out


# ---------------------------------------------------------------- the path (L9)

def zero_fallback_strip() -> list[list[float]]:
    """The strip that the logger writes for an invalid fit (logger.cpp:126-139): a = b = c = 0 and no extent, so x
    runs over the fallback 2 to 40 m and every lateral value is 0."""
    x0, x1 = 2.0, 40.0
    strip = []
    for index in range(PATH_SAMPLES):
        x = f32(x0 + f32(f32(x1 - x0) * f32(f32(float(index)) / float(PATH_SAMPLES - 1))))
        strip.append([-0.0, -x])
    return strip


def is_zero_fallback(strip: list) -> bool:
    fallback = zero_fallback_strip()
    return len(strip) == len(fallback) and all(point[0] == 0.0 and point[1] == other[1]
                                               for point, other in zip(strip, fallback))


def path_points(frame_id: int, entities: dict) -> tuple[list[dict], str]:
    """The path of one frame and the decision taken on it (L9)."""
    strips = entities.get(PATH, {}).get("LineStrips2D:strips")
    if not strips:
        return [], "left out: no strip logged"
    strip = strips[0]
    if is_zero_fallback(strip):
        return [], "left out: the logger's zero fallback, the strip of an invalid fit"
    if frame_id == FIRST_RESULT_FRAME:
        cte = entities.get(CTE, {}).get(SCALARS, [0.0])[0]
        if cte == 0.0:
            return [], "left out: the first fusion update without a non-zero filtered cross-track error"
    return [{"ahead": -point[1], "left": -point[0]} for point in strip], "taken: not the zero fallback"


# ---------------------------------------------------------------- objects (the panel's ground point)

def level(label: str) -> int:
    """The level of a detection: the number of the logger's label cls<class id> (logger.cpp:103)."""
    match = LABEL.fullmatch(label)
    if not match:
        raise TranslationError(f"the detection label {label!r} is not cls<number>")
    return int(match.group(1))


def px_to_world(m: list[list[float]], u: float, v: float) -> tuple[float, float] | None:
    """The panel's px_to_world (visualization/src/occupancy_view.cpp:522-531)."""
    x, y = perspective_transform(m, u, v)
    if not (math.isfinite(x) and math.isfinite(y)):
        return None
    if x < -2.0 or x > f32(PANEL_X_MAX + 8.0):
        return None
    return x, y


def scene_objects(entities: dict, m: list[list[float]]) -> list[dict]:
    """One object per logged box that the panel places (occupancy_view.cpp:543-554), at the world point of the
    middle of the box's bottom edge; the truck rule and the voxel sizes are the panel's estimates and stay out.

    The logger writes each box as a center and a half size (boxes2d_ext.cpp:78-82 of the Rerun C++ SDK 0.34.1:
    half = size * 0.5f, center = min + half); the corners are taken back as center -/+ half in float."""
    boxes = entities.get(BOXES)
    if not boxes:
        return []
    out = []
    for (cx, cy), (hx, hy), label in zip(boxes["Boxes2D:centers"], boxes["Boxes2D:half_sizes"],
                                         boxes["Boxes2D:labels"], strict=True):
        x1, x2, y2 = f32(cx - hx), f32(cx + hx), f32(cy + hy)
        box_level = level(label)
        middle = f32(0.5 * f32(x1 + x2))
        corners = [px_to_world(m, x1, y2), px_to_world(m, x2, y2), px_to_world(m, middle, y2)]
        if None in corners:
            continue
        x, y = corners[2]
        out.append({"objectPosition": {"ahead": x, "left": y}, "level": box_level})
    return out


# ---------------------------------------------------------------- one frame

def fused(entities: dict) -> tuple[float, float] | None:
    distance = entities.get(DISTANCE, {}).get(SCALARS)
    speed = entities.get(SPEED, {}).get(SCALARS)
    if not distance or not speed:
        return None
    return distance[0], speed[0]


def message(frame_id: int, entities: dict, m: list[list[float]], capture_time: float) -> tuple[dict, str] | None:
    """DisplaySceneMessage of one frame and its path decision; None for a frame without a fused value (L25)."""
    values = fused(entities)
    if values is None:
        return None
    paths, decision = path_points(frame_id, entities)
    out = {"captureTime": capture_time, "lanePoints": lane_points(entities, m), "pathPoints": paths,
           "sceneObjects": scene_objects(entities, m)}
    distance, speed = values
    if distance < ACTED_ON_LIMIT_M:
        out["actedOnObjectDistance"] = distance
        out["actedOnObjectSpeed"] = speed
    return out, decision


# ---------------------------------------------------------------- the capture time join (L8 corrected)

def interface_lines(text: str) -> list[dict]:
    """The complete lines of the candidate-side interface log (each ended by a newline)."""
    return [json.loads(line) for line in text.split("\n")[:-1] if line.strip()]


def capture_times(frame_ids: list[int], lines: list[dict]) -> dict[int, float]:
    """The capture time of each frame by L8: a time join only, by count and code order, refused as a whole on any
    break. Camera lines are `pass.camera_image`, commands `out.driving_command`."""
    events = [line for line in lines if line.get("kind") in ("pass.camera_image", "out.driving_command")]
    cameras = [line for line in events if line["kind"] == "pass.camera_image"]
    commands = [line for line in events if line["kind"] == "out.driving_command"]
    if not events or events[0]["kind"] != "pass.camera_image" or len(cameras) != len(commands) + 1:
        raise TranslationError(f"the join needs camera lines = commands + 1 with a camera line first; got "
                               f"{len(cameras)} camera lines and {len(commands)} commands")
    for k, command in enumerate(commands, start=1):
        if command["issueTime_sim_s"] != cameras[k]["sim_s"]:
            raise TranslationError(f"command {k}'s issueTime_sim_s {command['issueTime_sim_s']!r} is not camera "
                                   f"line {k + 1}'s sim_s {cameras[k]['sim_s']!r}")
    expected = list(range(FIRST_RESULT_FRAME, len(commands) + FIRST_RESULT_FRAME))
    if list(frame_ids) != expected:
        raise TranslationError(f"the recording's frames must be {expected[:1]} to {expected[-1:]}, got "
                               f"{list(frame_ids)[:3]} ...")
    return {frame_id: cameras[frame_id - 1]["sim_s"] for frame_id in frame_ids}


# ---------------------------------------------------------------- the scene file

NOT_GIVEN = [
    "a capture time: the recording's frame is a pass counter and log_time a wall clock; captureTime is joined from "
    "the candidate-side interface log by count and code order",
    "the path's validity flag: a strip is taken only when it is not the logger's zero fallback",
    "box corners: they are taken back from the logged centers and half sizes in float",
    "detection scores, and a validity flag of the fused closest object",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scene_id(run: str, frame_id: int) -> str:
    return f"{run.lower().replace('_', '-')}-frame{frame_id}"


def translate(frames: dict, homography: str, interface: str, revision: str, session: str, run: str,
              files: dict) -> dict:
    """The scene file document of one run."""
    frame_ids = [frame["frame"] for frame in frames["frames"]]
    times = capture_times(frame_ids, interface_lines(interface))
    return _document(frames, homography, times, len(frame_ids), revision, session, run, files)


def translate_sample(sample: dict, homography: str, revision: str, session: str, run: str,
                     homography_file: dict) -> dict:
    """The scene file document of one run from a reduced real sample of its frames file (the lead's ruling L23).

    The sample holds the selected frames only, in the frames file's form. Its header names the frames file it is cut
    from, with the run's frame count, and the interface log with the capture times that the join over the whole log
    gave these frames. The selection runs again on the sample's frames only."""
    frame_ids = [frame["frame"] for frame in sample["frames"]]
    if sample["frameIds"] != frame_ids:
        raise TranslationError(f"the sample's frameIds {sample['frameIds']} are not its frames {frame_ids}")
    join = sample["captureTimeJoin"]
    times = {int(frame): time for frame, time in join["captureTimes"].items()}
    if sorted(times) != sorted(frame_ids):
        raise TranslationError(f"the sample's capture times are for frames {sorted(times)}, not {frame_ids}")
    reduced = sample["reducedFrom"]
    files = {"frames": {"file": reduced["file"], "sha256": reduced["sha256"]}, "homography": homography_file,
             "interface": {"file": join["file"], "sha256": join["sha256"]}}
    return _document(sample, homography, times, reduced["frames"], revision, session, run, files)


def _document(frames: dict, homography: str, times: dict[int, float], recording_frames: int, revision: str,
              session: str, run: str, files: dict) -> dict:
    h = load_homography(homography)
    sizes = {(frame["entities"][RAW]["Image:format"]["width"], frame["entities"][RAW]["Image:format"]["height"])
             for frame in frames["frames"] if RAW in frame["entities"]}
    if len(sizes) != 1:
        raise TranslationError(f"the raw frame size must be one size for set_H_resized, got {sorted(sizes)}")
    m = homography_px_to_world(h, *sizes.pop())
    candidates, decisions = [], {}
    for frame in frames["frames"]:
        result = message(frame["frame"], frame["entities"], m, times[frame["frame"]])
        if result is None:
            continue
        candidates.append((frame["frame"], result[0]))
        decisions[str(frame["frame"])] = result[1]
    import select_frames

    chosen = select_frames.select(candidates)
    detail = {
        "recording": frames["recording"], "session": session, "run": run, "frameIds": [f for f, _ in chosen],
        "recordingFrames": recording_frames, "reader": frames["extractor"], "candidateRevision": revision.strip(),
        "homography": files["homography"], "framesFile": files["frames"],
        "captureTimeJoin": {**files["interface"], "rule": "camera lines = commands + 1 with a camera line first; "
                            "command k's issueTime_sim_s = camera line k+1's sim_s; frame f takes camera line f's "
                            "sim_s; an assumption of order, never a source of scene content"},
        "pathDecisions": {str(f): decisions[str(f)] for f, _ in chosen}, "selectionRule": select_frames.RULE,
        "notGiven": NOT_GIVEN,
    }
    return {"carrier": scene_form.CARRIER, "carrierVersion": scene_form.CARRIER_VERSION,
            "source": {"kind": "recorded-run-replay", "detail": detail},
            "scenes": [{"sceneId": scene_id(run, f), "message": m_} for f, m_ in chosen]}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("frames", "homography", "interface", "revision", "session", "run", "out"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args(argv)
    paths = {name: Path(getattr(args, name)) for name in ("frames", "homography", "interface", "revision")}
    files = {name: {"file": paths[name].name, "sha256": _sha256(paths[name])}
             for name in ("frames", "homography", "interface")}
    try:
        document = translate(json.loads(paths["frames"].read_text(encoding="utf-8")),
                             paths["homography"].read_text(encoding="utf-8"),
                             paths["interface"].read_text(encoding="utf-8"),
                             paths["revision"].read_text(encoding="utf-8"), args.session, args.run, files)
        text = scene_form.dump(document)
    except (TranslationError, scene_form.SceneFormError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    Path(args.out).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

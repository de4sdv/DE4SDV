"""Make a tiny Rerun recording with the entity paths and archetypes of the candidate's logger (pytest-free).

Run with the interpreter of the lane's Rerun venv (DE4SDV_RERUN_PYTHON), never with the CI venv:

    <rerun python> replay_testkit_recording.py <out.rrd> [--repeat-distance]

With --repeat-distance, frame 3 logs its fused distance twice, a frame that the extraction refuses.

The entity paths, archetypes and the one `frame` sequence per frame follow
VisionPilot/modules/logging/src/logger.cpp at 014e0e7a (lines 52-57 images, 59-147 inference, fusion and path,
149-168 plan, 183-205 the frame). The values are hand-made test values, not cut from a recording. The module imports
nothing of pytest, because the test runs it in a subprocess of another interpreter.
"""

from __future__ import annotations

import sys

APPLICATION_ID = "replay_testkit"

#: Per frame id: (fused distance m, fused speed m/s, detection labels); frames 2 to 5, as the pipeline's first
#: result has frame id 2 (inference.cpp:152-159 and :197 at 014e0e7a).
FRAMES = {
    2: (42.5, -1.25, ["cls1", "cls2"]),
    3: (150.0, 0.0, []),
    4: (61.0, 0.5, ["cls7"]),
    5: (70.25, -0.75, []),
}


def make(path: str, repeat_distance: bool = False) -> None:
    import numpy as np
    import rerun as rr

    rec = rr.RecordingStream(APPLICATION_ID)
    rec.save(path)
    for frame_id, (distance, speed, labels) in FRAMES.items():
        rec.set_time("frame", sequence=frame_id)
        image = np.zeros((2, 4, 3), dtype=np.uint8)
        rec.log("images/raw", rr.Image(image, color_model="BGR"))
        rec.log("images/warped_bev", rr.Image(image, color_model="BGR"))
        rec.log("images/cropped", rr.Image(image, color_model="BGR"))
        rec.log("inference/auto_drive/dist_normalized", rr.Scalars(0.5))
        rec.log("images/cropped/auto_steer_waypoints", rr.Points2D([[512.0, 0.0], [520.0, 511.0]]))
        rec.log("inference/auto_steer/num_waypoints", rr.Scalars(2.0))
        if labels:
            mins = [[10.0 * (i + 1), 20.0] for i in range(len(labels))]
            sizes = [[5.0, 8.0] for _ in labels]
            rec.log("images/cropped/auto_speed_detections",
                    rr.Boxes2D(mins=mins, sizes=sizes, labels=labels))
        rec.log("inference/auto_speed/num_detections", rr.Scalars(float(len(labels))))
        rec.log("fusion/cipo/distance_m", rr.Scalars(distance))
        if repeat_distance and frame_id == 3:
            rec.log("fusion/cipo/distance_m", rr.Scalars(distance))
        rec.log("fusion/cipo/velocity_ms", rr.Scalars(speed))
        rec.log("fusion/lateral/cte_m", rr.Scalars(-0.0625 * frame_id))
        rec.log("bev/filtered_path", rr.LineStrips2D([[[-0.1, -2.0], [-0.2, -21.0], [-0.4, -40.0]]]))
        rec.log("bev/ego", rr.Points2D([[0.0, 0.0]]))
        rec.log("planner/acceleration", rr.Scalars(0.0))
        rec.log("vehicle/ego_speed_ms", rr.Scalars(8.0))
    rec.flush()


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["--repeat-distance"]):
        sys.exit("usage: replay_testkit_recording.py <out.rrd> [--repeat-distance]")
    make(sys.argv[1], sys.argv[2:] == ["--repeat-distance"])

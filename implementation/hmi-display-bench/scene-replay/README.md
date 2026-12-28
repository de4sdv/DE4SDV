# Replay of the candidate's recorded perception (INC-HMI-001, slice 10b)

Status: draft, not yet validated.

## The problem

The first look draws scenes on a test host. Besides the scripted stand-in,
a second scene source comes from the candidate's Rerun recordings of the
2026-11-19 driver-assistance bench runs (owner decision of 2026-11-27).
The scenes must hold what the candidate gives and nothing else: no
estimate, no simulator record, no value that the candidate's code does
not compute.

This folder reads those recordings, extracts logged per-frame values, and
replicates the candidate's code to place them into `DisplaySceneMessage`.
It then writes the replay scene file through `../scene-form/scene_form.py`.

## Model elements

The [HMI design](../../../textual-notation-of-model/packages/shared-assets/hmi/)
uses the [shared display boundary](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_system.sysml)
and the [verification cases](../../../textual-notation-of-model/packages/shared-assets/verification/hmi_verification.sysml).

- `gapHmiSceneContent` in the shared display model: the candidate's detections carry a
  level, and the closest object in its path carries a distance and a
  speed. Other detections are placed via the candidate's camera geometry,
  which must match the simulated camera. Panel estimates stay out.
- `HmiDisplaySystem` in
  the shared display model: no simulator record, no estimate of the display's own;
  the candidate's files are only read.
- The form in the [realization](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_physical_software_realization.sysml):
  `DisplaySceneMessage`, `DisplayScenePoint` and `DisplaySceneObject`
  with its level, "any other class as the scene gives it".
- The object that the system acts on lies below 150 m ("Object that the
  system acts on" in [`termsHmiDisplayRequirements`](../../../textual-notation-of-model/packages/shared-assets/hmi/hmi_display_needs_requirements.sysml)).
- The time of a scene: the capture time of the camera image of its result
  pass, in simulation time ("Time of a value" in `termsHmiDisplayRequirements`).

## The scripts

- `rerun_format_check.py <rrd> ...`: what a recording holds (timelines,
  entities, counts, ranges).
- `extract_rerun_frames.py <rrd> <frames.json>`: per `frame` value the
  logged values of the entities below, verbatim, with their log times. It
  never keeps an image column (of `/images/raw` only the size), and it
  refuses an entity with more than one row in a frame.
- `translate_frames.py --frames --homography --interface --revision
  --session --run --out`: the scene file of one run (pure Python).
- `select_frames.py`: the declared frame selection.

The first two scripts require Rerun's reader. By the owner decision of
2026-11-27, it runs only in its own test-host venv, never in the CI venv.
The last two run in CI.

## What the translation uses, and how

All code lines are of the candidate at `014e0e7a`, under `VisionPilot/`.

- `pathPoints` from `/bev/filtered_path`: the 30-point strip logged as
  `(-y, -x)` (`modules/logging/src/logger.cpp:123-143`). `ahead` is `-y`
  and `left` is `-x`, in logged order without resampling. Because the
  logger writes the strip regardless of fit validity, we keep it only when
  it differs from the zero fallback. An invalid path is all zero.
  `PathParams` defaults to `a = b = c = 0` and an empty extent
  (`modules/safety_guardian/fusion/include/fusion/lateral_fusion.hpp:128-139`).
  Each update starts from a fresh `PathParams`
  (`modules/safety_guardian/fusion/src/lateral_fusion.cpp:46-52`) and
  copies it into the estimate (`:55-64`). Every failed `fit_ransac` return
  yields the default (`:217`, `:258`, `:259`, `:262`). Its one other
  return (`:260`) comes from `fit_quadratic`, which is valid only at
  `:317-339` and defaults at `:302` and `:315`. With `a = b = c = 0` and
  no extent, the logger samples 2 to 40 m at lateral 0
  (`logger.cpp:131-139`). On frame 2, the first fusion update
  (`modules/models/src/inference.cpp:158-159`, `:207`), filtered
  cross-track error must also be non-zero. That filter starts only under
  a valid path (`lateral_fusion.cpp:76-80`, `:104-126`). Otherwise
  `pathPoints` is empty, and the scene file's `pathDecisions` says why. A
  valid fit of exactly zero is dropped too.
- `lanePoints` from `/images/cropped/auto_steer_waypoints`, through the
  panel's bridge (`modules/visualization/src/occupancy_bridge.cpp:48-69`).
  The logger keeps the points that the bridge keeps (confidence 0.5,
  `logger.cpp:80`, `occupancy_bridge.cpp:54`) with the same column
  (`logger.cpp:81`, `occupancy_bridge.cpp:55`). Its row uses the same
  formula in another float order (`logger.cpp:82` vs
  `occupancy_bridge.cpp:56-57`). We therefore recover each point's index
  from the logged row and compute the bridge's row from it. The matrix
  `H_resized` comes from `modules/models/src/inference.cpp:116-137` and
  `modules/common/include/common/utils.hpp:15-19`. It uses the run's
  `H.yaml` and logged raw frame size in float (`occupancy_bridge.cpp:26-30`),
  matching pinned OpenCV 4.6.0 (`modules/core/src/matmul.dispatch.cpp:556-567`,
  `matmul.simd.hpp:1832-1842`). The bridge's filters follow
  (`occupancy_bridge.cpp:64-65`). World x is ahead and y is left
  (`lateral_fusion.hpp:14-16`). The panel takes lane points only from a
  valid AutoSteer output (`occupancy_bridge.cpp:48`). An invalid output
  keeps all-zero confidences (`modules/models/src/auto_steer.cpp:63-73`,
  `modules/models/include/models/auto_steer.hpp:21`), so the logger
  writes no point (`logger.cpp:80`, `:85`).
- `sceneObjects` from `/images/cropped/auto_speed_detections`: one object
  per box placed by the panel (`modules/visualization/src/occupancy_view.cpp:522-554`)
  at its bottom-edge middle (`:545`, `:548`). A box is kept only when
  `px_to_world` places both bottom corners and the middle (`:546-548`;
  range `:529`, `kXMax` at `:373`). The logger writes each box as a center
  and half size (`logger.cpp:100-110`; Rerun C++ SDK 0.34.1
  `boxes2d_ext.cpp:78-82`). We recover corners as center minus and plus
  half in float, matching the panel up to one float rounding. `level` is
  the number of the label `cls<N>` (`logger.cpp:103`), passed through; a
  label without a number refuses the run. Nothing of the truck rule
  (`occupancy_view.cpp:549-557`), the box sizes or the voxels.
- `actedOnObjectDistance` and `actedOnObjectSpeed` from
  `/fusion/cipo/distance_m` and `/fusion/cipo/velocity_ms`
  (`logger.cpp:115-116`), verbatim, present exactly when the distance is
  below 150 m. The fused estimate is valid on every reachable return
  (`modules/safety_guardian/fusion/src/longitudinal_fusion.cpp`, lines
  63-73 and 138). The `:94` return keeps default `valid = false`
  (`modules/safety_guardian/fusion/include/fusion/longitudinal_fusion.hpp:14`).
  However, it is unreachable: it requires both measurements invalid
  (`:61`, `:77-83`, `:89-93`), in which case `:65` has already returned.
- `captureTime`: see below.

Unused: `/vehicle/ego_speed_ms` (the scene carries no vehicle speed),
`/planner/*`, `/inference/*` (the AutoDrive distance included), `/bev/ego`
and the images.

## The capture time: a time join, and an assumption

The recording's `frame` is the pipeline's pass counter
(`inference.cpp:158`, `:197`; first result at frame 2), and `log_time` is
a wall clock. Neither is a simulation time. Capture time comes from the
run's candidate-side `score_interface.jsonl` log, written by the bench's
interface patch (`implementation/driver-assistance-bench/score-interface/patches/0002-de4sdv-score-interface.diff`).
Each image handed to the loop is a `pass.camera_image` line with its
simulation timestamp. Each `out.driving_command` carries its pass's
capture time as `issueTime_sim_s`. In one result pass the loop writes the
command (`app/vision_pilot.cpp:174`) before it logs the frame (`:185`).

The join, by count and code order, holds a run only when all of these
hold, and refuses the whole run on any break:

1. camera lines = commands + 1, and the first of them is a camera line;
2. command k's `issueTime_sim_s` equals camera line k+1's `sim_s`
   exactly, for every k;
3. the recording's frames run from 2 to `commands + 1`, one row per
   entity per frame. Frame `f` takes camera line `f`'s `sim_s`.

The join is an assumption of order: the log and the recording share no
key. It gives the time only: no lane, path, object or distance comes from
the log or from any simulator record.

## The recordings

- score_run1 (session `incoming_20261119T174606Z`): replayed, one recorded
  frame; its `H.yaml` comes from the simulated camera's settings and pose.
- p10_1-full (session `incoming_20261119T134840Z`): out of the replay. Its
  `H.yaml` is the candidate's upstream calibration, not the simulated
  camera's, which `gapHmiSceneContent` in the shared display model requires.
- score_calib_steer (session `incoming_20261119T174606Z`): replayed, 541
  recorded frames; the same simulated camera's `H.yaml`. Its recording
  (4.5 GB) was read on the test host only, and only its extracted values
  are kept. Its scene file is regenerated from a reduced real sample,
  `tests/fixtures/score-calib-steer-frames.json` (frames 2 and 275 only,
  selected by the rule below). Each frame keeps only the values read by
  the translation, with capture times joined across the whole interface
  log.
  - The frames file of all 541 frames, `calib_steer-frames-f26ad29b.json`
    (2,904,355 bytes, sha256
    `4619638d6d72446e8ce0ee88b95eb5c16438738fc2425831ecd058e290cfdd42`),
    is the evidence of the selection. It is kept outside the repository;
    the sample's header names it.
  - This run places no object. Its only label, `cls3`, lies on 44 boxes,
    all outside the -2 m to 158 m placing range (`occupancy_view.cpp:529`).
    Here, `kXMax` is 150 m (`:373`) plus 8 m.
    Specifically, 34 boxes project beyond 158 m. The other 10 have their
    bottom edge partly or wholly at or above the horizon, projecting behind
    the camera. The panel places none of them.
  - Frame 275 still has an object that the system acts on, at
    33.06671905517578 m. The acted-on pair comes from `/fusion/cipo/*`,
    whereas object marks come from placed boxes. Thus, a bar can stand
    without a mark.

The `file` fields of `homography` in both scene files and of
`captureTimeJoin` in `score_run1` name committed copies in `tests/fixtures/`.
Each copy is byte-equal to the run's `H.yaml` and `score_interface.jsonl`
(same SHA-256).

## Frame selection

`select_frames.py` applies a fixed rule before inspecting any frame:
- first frame with an object the system acts on;
- frame with the most scene objects;
- first frame with a level-2 object;
- first frame without an object the system acts on; and
- first frame without a scene object.
Ties go to the lowest frame id. Each frame appears at most once, at most
six frames total, in frame order. A frame without a fused value is skipped.

The rule counts scene objects (the boxes the panel places; see
`sceneObjects` above), not every logged box. Because the display shows
placed objects only, this reflects the rule's reading of the candidate's
"detections" (`gapHmiSceneContent` in the shared display model).

## Tests

`tests/test_replay_*.py`. The format check and extraction run on a tiny
SDK-made recording (`tests/replay_testkit_recording.py`). They use the
interpreter named by `DE4SDV_RERUN_PYTHON`, and skip without it. The
translation, the time join, the selection and the scene file run in CI.
The `score_run1` scene file is regenerated from real samples in
`tests/fixtures/` (each under 50 KB): extracted frame values, `H.yaml`,
and interface log. Its header fields hold the recording's SHA-256 and
frame ids. The `score_calib_steer` scene file is regenerated from the same
`H.yaml` and its reduced sample (under 50 KB). Its header fields hold the
recording's and frames file's SHA-256 and frame ids. That test does not
run the selection over the whole run; the frames file named above is its
evidence.

## What it is not

The scenes are a replay of a recorded run, not the car's display. The
reader is a test-side reading of a recording, not the open realization
translation into `DisplaySceneMessage` (`hmi_display_physical_software_realization.sysml, DisplaySceneMessage`).
The recording is no output of the candidate at its boundary
(`gapHmiSceneOutput` in the shared display model). Nothing here judges
how well the candidate perceives. It meets no requirement, runs no
verification case, and gives no verdict or evidence
(`hmi_verification.sysml, hmiCounterClaimEnvironmentOpenNoVerdict`). A verdict read on
these scenes holds for them, not for a candidate output
(`hmi_verification.sysml, hmiCounterClaimSceneFromAStandIn`).

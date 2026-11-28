# Replay of the candidate's recorded perception (INC-HMI-001, slice 10b)

Status: draft, not yet validated.

## The problem

The first look draws scenes on a test host. Besides the scripted stand-in,
a second scene source comes from the driving candidate's own Rerun
recordings of the driver-assistance increment's bench runs of 2026-11-19
(owner decision of 2026-11-27). The scenes must hold what the candidate
gives and nothing else: no estimate, no simulator record, no value that
the candidate's code does not compute.

This folder reads the recordings, extracts the candidate's logged values
per frame, places them in the display's own form, `DisplaySceneMessage`,
with the candidate's code replicated, and writes the replay scene file
through `../scene-form/scene_form.py`.

## Model elements

The model files named here lie in
`textual-notation-of-model/packages/features/hmi/`. FRM, REQ and REAL stand
for `hmi_display_framing.sysml`, `hmi_display_needs_requirements.sysml`
and `hmi_display_physical_software_realization.sysml`.

- gapHmiSceneContent (FRM:312-327): the candidate's detections carry a
  level; the closest object in its path carries a distance and a speed;
  the other detections are placed through the candidate's camera geometry,
  which has to match the simulated camera; the panel's own estimates stay
  out.
- hmiSimulatorTruthOutOfScope (FRM:194-200) and
  hmiCandidateChangeOutOfScope (FRM:234-240): no simulator record, no
  estimate of the display's own; the candidate's files are only read.
- The form: `DisplaySceneMessage` (REAL:167-186), `DisplayScenePoint`
  (REAL:188-195), `DisplaySceneObject` with its level, "any other class as
  the scene gives it" (REAL:197-205).
- The object that the system acts on lies below 150 m (REQ:353-356).
- The time of a scene: the capture time of the camera image of its result
  pass, in simulation time (REQ:393-395).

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

The first two need Rerun's reader, a test-side tool installed only in a
venv of its own on the test host, never in the CI venv (owner decision of
2026-11-27). The last two run in CI.

## What the translation uses, and how

All code lines are of the candidate at `014e0e7a`, under `VisionPilot/`.

- `pathPoints` from `/bev/filtered_path`, the 30-point strip that the
  logger writes as `(-y, -x)` (`modules/logging/src/logger.cpp:123-143`):
  `ahead` is minus the second logged value and `left` minus the first, in
  the logged order, with no resampling. The strip is logged whether or not
  the fit is valid, so it is taken only when it differs from the zero
  fallback. An invalid path is all zero: `PathParams` defaults to
  a = b = c = 0 and an empty extent
  (`modules/safety_guardian/fusion/include/fusion/lateral_fusion.hpp`,
  lines 128-139); each update starts from a fresh one
  (`modules/safety_guardian/fusion/src/lateral_fusion.cpp:46-52`) and
  copies it into the estimate (`:55-64`); every return of `fit_ransac`
  without a fit gives the default (`:217`, `:258`, `:259`, `:262`), and its
  one other return (`:260`) is the result of `fit_quadratic`, valid only at
  `:317-339` and the default at `:302` and `:315`. With a = b = c = 0 and
  no extent the logger samples 2 to 40 m at lateral 0
  (`logger.cpp:131-139`). On frame 2, the first fusion update
  (`modules/models/src/inference.cpp:158-159`, `:207`), the filtered
  cross-track error must also be non-zero, since its filter is started only
  under a valid path (`lateral_fusion.cpp:76-80`, `:104-126`). Otherwise
  `pathPoints` is empty, and the scene file's `pathDecisions` says why. A
  valid fit of exactly zero is dropped too.
- `lanePoints` from `/images/cropped/auto_steer_waypoints`, through the
  panel's bridge (`modules/visualization/src/occupancy_bridge.cpp:48-69`).
  The logger keeps the points that the bridge keeps (confidence 0.5,
  `logger.cpp:80`, `occupancy_bridge.cpp:54`) with the same column
  (`logger.cpp:81`, `occupancy_bridge.cpp:55`); its row is the same formula
  in another float order (`logger.cpp:82` against
  `occupancy_bridge.cpp:56-57`), so each point's index is found from the
  logged row and the bridge's row is computed from it. The matrix is
  `H_resized` (`modules/models/src/inference.cpp:116-137`, with
  `modules/common/include/common/utils.hpp:15-19`) from the run's `H.yaml`
  and the logged raw frame size, in float (`occupancy_bridge.cpp:26-30`),
  applied as OpenCV 4.6.0, the bench's pin, does it
  (`modules/core/src/matmul.dispatch.cpp:556-567` and
  `matmul.simd.hpp:1832-1842` of OpenCV). The bridge's filters follow
  (`occupancy_bridge.cpp:64-65`). World x is ahead and y is left
  (`lateral_fusion.hpp:14-16`). The panel takes lane points only from a
  valid AutoSteer output (`occupancy_bridge.cpp:48`). An invalid output
  keeps all-zero confidences (`modules/models/src/auto_steer.cpp:63-73`,
  `modules/models/include/models/auto_steer.hpp:21`), so the logger
  writes no point (`logger.cpp:80`, `:85`).
- `sceneObjects` from `/images/cropped/auto_speed_detections`: one object
  per box that the panel places
  (`modules/visualization/src/occupancy_view.cpp:522-554`), at the world
  point of the middle of the box's bottom edge (`:545`, `:548`), kept only
  when the panel's `px_to_world` places its two bottom corners and its
  middle (`:546-548`; range `:529`, `kXMax` at `:373`). The logger writes
  each box as a center and a half size (`logger.cpp:100-110`;
  `boxes2d_ext.cpp:78-82` of the Rerun C++ SDK 0.34.1), so the corners are
  taken back as center minus and plus half in float: equal to the panel's
  corners up to the rounding of one float operation. `level` is the number
  of the label `cls<N>` (`logger.cpp:103`), passed through; a label without
  a number refuses the run. Nothing of the truck rule
  (`occupancy_view.cpp:549-557`), the box sizes or the voxels.
- `actedOnObjectDistance` and `actedOnObjectSpeed` from
  `/fusion/cipo/distance_m` and `/fusion/cipo/velocity_ms`
  (`logger.cpp:115-116`), verbatim, present exactly when the distance is
  below 150 m. The fused estimate is valid on every reachable return
  (`modules/safety_guardian/fusion/src/longitudinal_fusion.cpp`, lines
  63-73 and 138). The return at `:94` keeps the default `valid = false`
  (`modules/safety_guardian/fusion/include/fusion/longitudinal_fusion.hpp`,
  line 14), but it cannot be reached: it needs both measurements invalid
  (`:61`, `:77-83`, `:89-93`), and then `:65` has already returned.
- `captureTime`: see below.

Unused: `/vehicle/ego_speed_ms` (the scene carries no vehicle speed),
`/planner/*`, `/inference/*` (the AutoDrive distance included), `/bev/ego`
and the images.

## The capture time: a time join, and an assumption

The recording's `frame` is the pipeline's own pass counter
(`inference.cpp:158` and `:197`; the first result is frame 2) and its
`log_time` a wall clock: neither is a simulation time. The capture time
comes from the candidate-side interface log `score_interface.jsonl` of the
same run, written by the bench's interface patch inside the candidate's
binary
(`implementation/driver-assistance-bench/score-interface/patches/`, file
`0002-de4sdv-score-interface.diff`). Each image handed to the loop is a
camera line `pass.camera_image` with its own simulation timestamp, and
each command `out.driving_command` carries the capture time of its pass as
`issueTime_sim_s`. In one result pass the loop writes the command
(`app/vision_pilot.cpp:174`) before it logs the frame (`:185`).

The join, by count and code order, holds a run only when all of these
hold, and refuses the whole run on any break:

1. camera lines = commands + 1, and the first of them is a camera line;
2. command k's `issueTime_sim_s` equals camera line k+1's `sim_s`
   exactly, for every k;
3. the recording's frames are exactly 2 to commands + 1, each entity with
   one row per frame; frame f takes camera line f's `sim_s`.

The join is an assumption of order: the log and the recording share no
key. It gives the time only: no lane, path, object or distance comes from
the log or from any simulator record.

## The recordings

- score_run1 (session `incoming_20261119T174606Z`): replayed, one recorded
  frame; its `H.yaml` comes from the simulated camera's settings and pose.
- p10_1-full (session `incoming_20261119T134840Z`): out of the replay. Its
  `H.yaml` is the candidate's upstream calibration, not the simulated
  camera's, which gapHmiSceneContent requires (FRM:317-319).
- score_calib_steer (session `incoming_20261119T174606Z`): replayed, 541
  recorded frames; the same simulated camera's `H.yaml`. Its recording
  (4.5 GB) was read on the test host only, and only its extracted values
  are kept. Its scene file is regenerated from a reduced real sample of
  its frames file, `tests/fixtures/score-calib-steer-frames.json`: frames
  2 and 275 only, the frames that the rule below picks, and of each only
  the values that the translation reads, with the capture times that the
  join over the whole interface log gave them.
  - The frames file of all 541 frames, `calib_steer-frames-f26ad29b.json`
    (2,904,355 bytes, sha256
    `4619638d6d72446e8ce0ee88b95eb5c16438738fc2425831ecd058e290cfdd42`),
    is the evidence of the selection. It is kept outside the repository;
    the sample's header names it.
  - This run places no object. Its only label, `cls3`, lies on 44 boxes,
    all outside the panel's placing range of -2 m to 158 m
    (`occupancy_view.cpp:529`; `kXMax` of 150 m at `:373` plus 8 m): 34
    of them project beyond 158 m, and 10 have their bottom edge, in whole
    or in part, at or above the camera's horizon, where the projection
    gives a point behind the camera. The panel places none of them.
  - Frame 275 still has an object that the system acts on, at
    33.06671905517578 m. The acted-on pair comes from the fused value
    (`/fusion/cipo/*`), while the object marks come from the placed boxes,
    so a bar can stand without a mark.

The `file` fields of `homography` in both scene files and of
`captureTimeJoin` in score_run1's name the committed copies in
`tests/fixtures/`, byte-equal to the run's `H.yaml` and
`score_interface.jsonl` (the same SHA-256).

## Frame selection

`select_frames.py` holds a rule fixed before any frame is looked at: the
first frame with an object that the system acts on, the frame with the
most scene objects, the first frame with a level-2 object, the first
frame without an object that the system acts on, and the first frame
without a scene object; ties to the lowest frame id; each frame once, at
most six, in frame order. A frame without a fused value is skipped.

The rule counts scene objects, the boxes that the panel places (see
`sceneObjects` above), not every logged box: the display shows placed
objects only, so this is the rule's reading of the candidate's
"detections" (FRM:312-327).

## Tests

`tests/test_replay_*.py`. The format check and the extraction run on a
tiny recording that the same SDK makes
(`tests/replay_testkit_recording.py`) through the interpreter that
`DE4SDV_RERUN_PYTHON` names, and skip without it. The translation, the
time join, the selection and the scene file run in CI. The scene file is
regenerated from real samples in `tests/fixtures/`: score_run1's extracted
frame values (its recording's SHA-256 and frame ids in the header
fields), its `H.yaml` and its interface log, each under 50 KB. The
score_calib_steer scene file is regenerated from its reduced sample
(under 50 KB; its recording's and its frames file's SHA-256 and its frame
ids in the header fields) and the same `H.yaml`. That test does not run
the selection over the whole run; the frames file named above is its
evidence.

## What it is not

The scenes are a replay of a recorded run, not the car's display. The
reader is a test-side reading of a recording, not the translation of the
candidate's scene into `DisplaySceneMessage`, which the realization leaves
open (REAL:91-94), and the recording is no output of the candidate at its
boundary (FRM:292-311). Nothing here judges how well the candidate
perceives. It meets no requirement, runs no verification case and gives
no verdict or evidence
(`hmi_display_verification_evidence.sysml:1166-1172`); a verdict read on
these scenes holds for them, not for an output of the candidate
(`hmi_display_verification_evidence.sysml:1109-1117`).

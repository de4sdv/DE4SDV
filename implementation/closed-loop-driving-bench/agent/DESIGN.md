# drivingAgent: design (slice 10b)

The FEO agent of phase 8 (`DrivingAgentApplication`) runs as one process on the
S-CORE host using one FEO primary agent (`signalling_direct_mpsc`). It runs
four activities in one chain on one worker, each a Rust shell over a C++
library. The interfaces are in `../interfaces/ICD.md`. This file fixes the
inside of the agent.

## Chain and pacing

```text
LibCarla threads ──(frame set N complete, or its deadline)──► datagram to FEO_PACE_SOCKET
FEO scheduler (event-trigger patch): wake → drain → one chain:
  0 conditionInputs ─► FEO topic driving/inputs (InputsMsg) + driving/condition (ConditionMsg) + driving/ego (EgoMsg)
                       └► mw::com ego_motion_sample
  1 inferPlan       ─► FEO topic driving/plan (PlanMsg)                 └► mw::com plan
  2 superviseLoop   ─► FEO topic driving/valid_plan + driving/mode      └► mw::com mode
  3 commandVehicle  ─► mw::com command (to the actuation adapter)
dependencies: 1←0, 2←1, 3←2 (and 3←0 for the ego sample)
```

## Frame store (C++, process-global, in `agent_common`)

- **Ring of 8 slots.** Each slot is keyed by the CARLA world frame number. It holds:
  - six camera images: BGRA bytes, width, height, fov, image frame number, arrival monotonic ns;
  - the hero's snapshot of that frame: transform, velocity, acceleration, angular velocity, arrival monotonic ns;
  - the rasters (`map_context`, `route_mask`), filled by `conditionInputs`.
- **When a slot is ready:**
  - Normally, when its snapshot and all six images are in.
  - Otherwise at a deadline of 95 ms of monotonic time after its snapshot arrived. This lets a missing or late camera become an input condition (REQ-DRIVING-023) instead of a stall.
  - A ready slot sends one datagram to the pace socket.
- **Slot ownership:**
  - LibCarla callbacks write only into slots that are not ready.
  - `conditionInputs` takes the newest ready slot plus older ready slots merged by
    FEO (at most 4, newest of them; "Merged frames"). It locks them until the
    planner has copied their images within `conditionInputs`.
  - Older ready slots beyond those are counted as skipped; older slots still filling are dropped as incomplete.

## conditionInputs (input activity)

- **startup:**
  - connects the client to the simulator host and waits for the hero (role_name `hero`);
  - finds its six cameras by role_name `cam_front`, `cam_front_left`, `cam_front_right`, `cam_rear_left`, `cam_rear`, `cam_rear_right`, the names the world-side rig gives them, and `Listen`s. The agent's records name each camera by the checkpoint's slot instead (`front`, `front_left`, `front_right`, `rear_left`, `rear`, `rear_right`; ICD A25);
  - registers `OnTick`;
  - loads the map and route through the navigation library (S3);
  - offers the mw::com `ego_motion_sample` skeleton.
- **step:**
  - takes the newest ready slot and merged frames. It conditions merged frames
    into histories oldest first and plans only the newest ("Merged frames"
    below);
  - computes the capture times from the frame index (`CaptureTimeMicros`; each camera's own image frame number gives its capture time);
  - updates the camera history (per camera, the frame references the checkpoint's history layout needs) and the 64-row ego-motion history;
  - gives the checkpoint zeroed yaw rate and curvature in the history
    (REQ-DRIVING-008 as amended 2026-11-09, GAP-DRIVING-010; owner decision of
    2026-11-09). This matches upstream's closed-loop check
    (`experiment/closed-loop/replay_driver.py`: `egomotion[:, 2:] = 0`), applied
    before `adapt_egomotion_history`. Measured yaw rate still goes to the
    published sample and C1 world record. C2 records the zeroed copy the
    checkpoint took, as REQ-DRIVING-008 reads it. CL5 showed the effect: plans no
    longer left the lane within seconds. However, the vehicle drifted steadily
    to one side without steering back and drove straight at a left-turn
    junction;
  - rasterizes the route and the map at the ego pose of the step;
  - fills the input condition, one bit per cause of REQ-DRIVING-023 to -025.
    A camera missing the frame deadline uses its newest valid image ("Late
    camera image" below);
  - writes the FEO topics;
  - publishes the ego-motion sample (VSS units) on mw::com.
- **Frame of the motion sample:** CARLA's velocity and acceleration are rotated into the vehicle frame. The signs follow the model's VSS signals: yaw rate positive to the left, CARLA's z angular velocity negated, in deg/s.
- **Primed** (C2 `primed`, `priming.complete`, and inferPlan's choice between warming and planning; ICD A26): with an engine, the engine's answer for a step it conditioned. A step it did not condition (an input condition, a refused checkpoint) is not in the histories, so it is never primed. Without an engine (the stand-in), the number of steps since the first one.
  - Before, an unconditioned step fell back to the step count. On the simulator
    host, a step with a missing camera logged `priming.complete` at frame 113.
    However, the engine's histories were first complete at frame 179.

## inferPlan (inference activity, embeds CPython)

- **startup:**
  - `Py_InitializeFromConfig` with `executable` set to the pinned venv's python and `install_signal_handlers = 0`, so FEO keeps SIGINT/SIGTERM;
  - imports `de4sdv_planner`;
  - `setup(config)`:
    - checkpoint SHA-256 against the configuration, refusing on a mismatch or a missing name (REQ-DRIVING-035);
    - cuDNN version check;
    - load with the runtime patches;
    - warm-up;
    - parity on the recorded sample;
    - `run_record.json` (REQ-DRIVING-033).
  - After `setup`, the GIL is released.
- **On refusal:** the activity starts but never plans. superviseLoop reports `kRefused` with `kCheckpointRefused`, and the commander commands the stop response from the first step.
- **step:**
  - `PyGILState_Ensure`;
  - `step(slot view)`: memoryviews over the slot's image buffers, the histories and the rasters; capture-safe preprocessing; the model call; the controls integrated into the pose;
  - returns 64 × (a, κ, x, y, ψ);
  - C++ fills `PlanMsg`/`DrivingPlanPayload` with the run record (REQ-DRIVING-034). It
    stamps the newest image capture time and production monotonic time
    (REQ-DRIVING-031);
  - publishes it on the FEO topic and mw::com.
- **while the agent primes:** on a clean step, `warm(frame)`, no plan (see "Warm-up while priming" below). A step with an input condition was not conditioned, so there is nothing to warm.

## superviseLoop

- Judges per step:
  - the input condition (REQ-DRIVING-023 to -025);
  - the plan: 64 finite pairs (REQ-DRIVING-027);
  - the plan's age against the step: a plan older than 300 ms of simulation time from the capture of its newest image (REQ-DRIVING-026).
- Passes the newest valid plan on, decides the mode (latching) and publishes it on both channels. It issues no command.

## commandVehicle

- The mode is driving:
  - Take the newest valid plan's sample at `k = round((step capture time − plan capture time) / 0.1 s)`, clamped to 0..63.
  - `acceleration = a[k]`.
  - `steeringAngle` by the configured command law; the run record names it (ICD A27):
    - `pure_pursuit`, shipped: reads the plan's path in the plan's own frame
      (vehicle at origin, heading along x; ICD A32). Lookahead is
      `4 m + 0.8 s · speed` (4 to 15 m). The target is the first sample after
      sample k at least lookahead from origin. Steering is
      `deg(atan(wheelbase · 2y/d²))` of its x and y.
    - `first_control`: `deg(atan(wheelbase · κ[k]))`. The checkpoint's first
      curvature sample leans right in its outputs while its path follows the
      road. On the simulator host, history yaw rate and curvature were zero
      (REQ-DRIVING-008). Steering on that single sample turned the vehicle off
      the road within seconds.
  - Limits and steering rate come from the vehicle configuration (REQ-DRIVING-011, -012).
- The mode is stop:
  - `acceleration = -4`, with the steering held at the last value computed from a valid plan (REQ-DRIVING-020, -021);
  - the same at standstill (REQ-DRIVING-022; the adapter holds the brake).
- REQ-DRIVING-026 is checked again at the command.
- Publish on mw::com `command`, stamped with the plan reference and the issue monotonic time (REQ-DRIVING-032).

## Process

- **Rust main:**
  - `de4sdv_agent_init(config_path)` runs before the primary starts. It opens the
    config and run logs, initializes the engine (`setup`), and attaches to the
    hero when `source = carla`. Engine `setup` covers pin, load, compile,
    warm-up, and parity (or refusal). It then writes the run record and starts
    the mw::com runtime with the manifest and offers;
  - builds the four activities on worker 40;
  - `PrimaryConfig { cycle_time: 100 ms (unused with the pace socket), timeout: 5 s, startup_timeout: 30 s }`. FEO waits for each activity's ready signal with `timeout`, so no startup may take 5 s (see stage 2).
- **Environment:** `FEO_PACE_SOCKET=/tmp/de4sdv_feo_pace.sock`, `LD_LIBRARY_PATH` = the uv CPython lib dir.
- **Logs:** `<run_dir>/score/drivingAgent.jsonl`. Every activity writes its `in.`/`out.` records, and the scheduler's `FEO_PACE` lines go to stderr, captured as `drivingAgent.stderr`.

## Decisions taken while building (2026-11-09)

- **Activities and data:**
  - The FEO topics carry `#[repr(C)]` mirrors of the C structs in `cc/agent_ffi.h`.
  - The plan travels as a byte-identical `DrivingPlanPayload`. The agent compares the C and Rust sizes at start and refuses to run on a difference.
  - Images, tensors and histories stay behind the FFI.
- **Embedded planner:**
  - The interpreter starts in `de4sdv_agent_init` on the main thread, and `setup` builds the engine there (stage 2). inferPlan's startup binds the engine to worker 40 (`bind_thread`). conditionInputs calls `de4sdv_planner.condition` for the GPU tiles, the camera history and the ego-motion rows; inferPlan calls `infer`. Both run on worker 40 under the GIL, so torch's thread-local autocast region, entered by `bind_thread`, holds.
  - Images reach Python as memoryviews over the frame-store buffers. They are released after every call; a view still exported fails the call.
- **Ego-motion history:**
  - Computed from the REF poses of frames k−65 … k with the CL harness's differences (`numpy.gradient`, rows `[1:-1]`, so the newest row is frame k−1). It is bit-identical with the harness: maximum difference 0.0 over 200 random trajectories (`python/tests`).
  - A frame's pose comes from the hero's world snapshot of that frame. The
    harness used the front image's sensor transform, which matches up to float32
    rounding.
- **Rasters:** S3's library renders them at the step's REF pose in C++ (`cc/navigation_input`, stage 2) and hands them to the planner as float32 buffers. The camera-only context is used when they are absent.
- **Commander:**
  - `pure_pursuit` takes its acceleration from `a[k]`, as `first_control` does; no speed controller is added.
  - A stop command issued without any valid plan names `planReference = "none"`.
- **Manifests:** each process's manifest is checked against the ICD's service table (`interfaces/tests/test_mw_com_manifests.py`). It caught the state publisher's swapped 7401/7402.

## Stage 1b: the decision logic and the frame store in the agent (2026-11-09)

- **Units:**
  - `cc/agent_logic` covers input conditions, supervision, the commander and the records the evaluators read.
  - `cc/frame_store` and `cc/pace_signal` cover the slots and the pace datagram.
  - Both are pure C++17 with their own tests: `cc/tests/run_tests.sh` runs them plain, with sanitizers (address, undefined behaviour, thread), the records check against `case-evaluators`, and `--mutations`.
  - `cc/rig.h` holds the one camera count both share.
  - The rule-to-code maps are in `cc/agent_logic.md` and `cc/frame_store.md`.
- **Stop reference:** a stop command names the plan its held steering was computed from, frozen when the stop begins. It is `none` when no driving command was ever computed (ICD section 4; REQ-DRIVING-011, -021; VC-DRIVING-022).
- **Cause order:** one cause per stop, in pipeline order (ICD section 4):
  1. the input conditions;
  2. an invalid plan that arrived in this step;
  3. the age of the newest valid plan.
- **Frame store use:** conditionInputs takes the newest ready slot. It releases the slot after the planner has copied the images, so no slot outlives its step. A step with an input condition is not conditioned and not inferred; the stop starts instead.
- **Run record (ICD section 8):** `de4sdv_agent_init` writes it once via
  `de4sdv_planner.write_run_record`, after engine setup and attach. Stage 1b
  wrote it in `inferPlan` startup instead.
  - Its identity is the first 16 hex digits of the record's SHA-256, computed with Python's `hashlib`.
  - `runRecord` and every `planReference` use that identity.
  - A refused checkpoint still writes the record; the bridge's `module_ready_` is separate from `started_`.
- **Refusal:** `kRefused` from the first step and no plan. Every command is the braking stop command naming `none`, which keeps the vehicle stopped (VC-DRIVING-035). There is no `stop_response.begin` record: the refusal is a mode, not a stop.
- **Records:**
  - C2 is `out.checkpoint_inputs` in the shape `runio.input_steps` reads: per camera the `name`, image frame, capture and arrival stamps, `valid`, `status` and history; `ego_motion_history`; `input_conditions`.
  - The commander logs its view, `in.plan`, whenever the newest valid plan changes.
- **Stage 1b found and fixed:**
  - the stage-1a C2 record had the wrong event name and field names;
  - plans named the stage instead of the run identity.
- **Open:**
  - `Supervisor::EndRun` is not called at shutdown. A `kRunEnd` stop record at the end of a nominal run would enter the stop-window evaluators; the bench controller's run end decides this.
  - ~~The LibCarla source must convert CARLA's angular velocity (deg/s) and its axes before the frame store sees it.~~ Done in stage 2 (`cc/ego_motion.h`).

## Stage 2: the engine before FEO, the CARLA source and the route channel (2026-11-09)

- **Engine before FEO.** The G4 run of 14:35 UTC failed: FEO aborted after 5 s
  (`Timeout(5s, "waiting for ready signal")`) while `inferPlan` built the
  engine (57 s). FEO's startup loop waits for every ready signal with the
  receive timeout (`timeout`, 5 s); `startup_timeout` only bounds the whole loop.
  So:
  - `setup` runs in `de4sdv_agent_init` (main thread) before the primary starts; a refused checkpoint is decided there too;
  - `inferPlan` startup calls `bind_thread` on worker 40 to enter persistent
    `no_grad` + `bf16` autocast on that thread. It makes three timed calls per
    context on fresh caches (first cuBLAS and cuDNN use). The stub engine reports
    the thread;
  - the frame source starts in conditionInputs' startup, after the engine, so no pace datagram queues up during the build.
- **CARLA source (`cc/carla_source`, LibCarla 0.9.16):**
  - Attach, before FEO starts: connect and wait for actors `hero` and the six
    `cam_*` (`sensor.camera.rgb`, parent `hero`), then read sizes and fov. The
    world side spawns them; the agent never spawns, ticks or controls.
  - The rig comes from one world frame. Wheels come from `GetPhysicsControl`
    (an RPC), and matrices come from the snapshot. The read counts only if the
    RPC returned within 50 ms of the tick without a newer tick. In the
    synchronous world nothing moves between ticks.
  - Start (`conditionInputs` startup): `Listen` on six cameras (BGRA, frame
    index, fov) and `OnTick` for `hero` `ActorSnapshot` into the frame store. A
    5 ms thread sweeps deadlines.
  - Rig gate: with CARLA as the source, a camera mount read back more than 10 mm off the profile (set_rig's `rig_pose_err_mm`) fails the startup.
  - The run record's `simulatorBuild` is the server's version (`GetServerVersion`).
- **Kinematics (`cc/ego_motion.h`, `tests/ego_motion_test.cpp`):** CARLA's
  world velocity and acceleration rotate into the vehicle frame using
  `GetMatrix` axes. Published samples use VSS signs (ISO 8855: lateral accel
  and yaw rate positive left), so CARLA's `y` and `z` enter negated. Stage 1b's
  conversion omitted negation; the fake world drove straight with zero yaw and
  hid it. Checkpoint rows come from REF poses in Python and were unaffected.
  The test is RED (4 failures) on the stage-1b signs.
- **`world_from_vehicle`** carries the rotation (stage 1b passed the translation only).
- **Route channel (`cc/route_listener`, `cc/navigation_input`):**
  - The listener keeps the newest valid `RouteAnnouncement` (272 bytes, interface version 2) from 127.0.0.1:47110; wrong sizes and versions are counted and dropped.
  - A new file or SHA-256 loads the route; the file's SHA-256 must equal the announced one. An announcement without a corridor withdraws the route (route_empty).
  - The raster pose is the harness's: REF from set_rig's origin, `x = p.x`, `y = -p.y`, `yaw = atan2(-fwd.y, fwd.x)`.
  - `set_rig` runs in conditionInputs' startup, so the origin exists at the first step (the route condition needs the raster, the raster needs the origin).
  - C2 gains `map_context_render_sim_ms`, `destination_cell_count`,
    `mapContext` {channels, height, width, geometry}, `routeMask` {channels,
    height, width, geometry, corridorCells, routeSha256, waypointsInWindow,
    waypointsOnCorridor}, `rasterPose`, and `render_ms`. These supply the fields
    `OBSERVABLES.md` listed as missing for VC-DRIVING-006 and -007.
  - Coverage uses upstream geometry (`map_to_ego`, `ego_to_pixel`): in-window
    route waypoints (2 px clear of edges and 10 m rear clip) must hit corridor
    cells. Two mutations of the mapping (mirrored lateral axis, swapped axes)
    fail the test.
  - Without `nav_map` the route channel is the stand-in, and the stage label says `-route-stand-in`.
- **Fake world:** uses per-camera sizes from a rig file (`fake_rig` from
  `scripts/make_fake_rig.py`, matching profile at 1920 px). Also uses
  `fake_route` to drive along a route's centre line.

## Warm-up while priming (2026-11-09)

- **What the G4 run showed.** The checkpoint planned in 119 ms per call
  (91 ms in setup) in bursts of 5, each followed by 67 frames without a plan.
  Supervision then stopped on `kPlanStale`.
  - The checkpoint keeps one camera history cache stream per 100 ms phase. A call is warm only when its stream holds the 7 history frames and its last commit was exactly 0.5 s earlier. Otherwise the model re-encodes the 7 history frames from the raw tiles: cold, longer than a frame.
  - The first plan of each phase was cold, so the first five plans overran the 100 ms chain. The event trigger merged the backlog into one chain for the newest frame (`FEO_PACE`: 26 cycles with `skipped` > 0).
  - The merged frame was never conditioned, so the 66-pose ego history broke and the agent primed again for 66 frames, with every stream cold again.
- **The warm-up.** While the agent primes (camera history complete, ego history not yet), inferPlan calls `warm(frame)` and produces no plan:
  - One engine call on the frame's phase stream: the real tiles, projections and capture timestamp, the recorded sample's ego history and the camera-only context. The output is discarded.
  - The cache holds only the model's base camera pyramid of each frame; its signature is the stream's dimensions, dtype and device. The call therefore leaves the cache exactly as a planning call would.
  - `warmup.WarmupScheduler` decides. A call that keeps a warm stream warm costs less than a frame and runs. A call that primes a cold stream runs only if its lag stays within 50 ms. Lag is how far the chain start trails the 100 ms frame grid, measured at `conditionInputs` calls.
  - The cost estimates come from bind_thread's calls (the first on a fresh cache is cold, the next two warm) and follow the measured calls.
  - The camera history needs 36 frames and the ego history 66, so the warm-up has 30 frames; by the first plan every stream is warm.
- **Records:** `warm` {frame, stream, warm: `warm` | `cold` | `skip`, reason, lag_ms, ms} for each decision once the camera history is complete; `stop` gains `warmCalls`. Each plan's `planner` record keeps `cache_before` (7 when the call was warm) and `counts`.
- **Tests (`python/tests/test_warmup.py`):**
  - A discrete-event model of the chain: one chain per frame event, the backlog merged into the newest frame, the cache rule.
  - Without the warm-up it reproduces the G4 failure: 5 cold plans, a merged frame, a 67-frame gap.
  - With it every plan is warm and no frame is lost, also under ±4 ms jitter.
  - The scheduler learns a slower host's measured cost and then defers cold calls. Predicted lag includes the chain's own time and the engine call.
  - The engine glue on fake caches, including a full stream whose last commit is not 0.5 s old: cold, its cache reset first.
  - Eight manual mutations of scheduler and glue failed the tests (not in a probe
    script):
    - ignored lag budget, unobserved lag, or lag omitting merged frames;
    - unrecorded measured costs, or predicted lag omitting chain time;
    - wrong next-phase stream, stale-commit stream treated as warm, or skipping
      camera history wait.
- **On the G4 (2026-11-09), with merged frames ("Merged frames" below).** Fake world: synthetic images and no route, so it shows timing, not driving.
  - 1,756 plans in 1,817 steps: a plan on every frame from the end of priming to the end of the run, no stop. Every plan was warm (`cache_before` 7).
  - Frame ready to command: p50 94.8 ms, p99 95.5 ms, max 96.9 ms; engine call p50 90.2 ms. Real-time factor 1.000 over the 175 s of planning.
  - The warm-up made 30 decisions: 5 cold, 23 warm, 2 deferred; the lag stayed at or below 45 ms.
  - The run before the warm-up and merged frames planned 125 times in 1,797 steps and stopped on `kPlanStale`.

## Merged frames (2026-11-09)

- **Why.** The bench's FEO event trigger runs one chain per wake-up, and a backlog of frame events becomes one chain for the newest frame. The frame store used to retire the older ready frames as skipped, so the planner never saw them.
  - One missing frame breaks the 66-pose ego-motion window, and the camera history of the frames 5, 10, ... 35 frames later.
  - The agent then primes again for 6.6 s without a plan. While driving, `kPlanStale` latches after 300 ms (REQ-DRIVING-026).
- **The take.** `TakeNewestReady(&merged)` hands over the newest ready frame and
  older untaken ready frames: oldest first, at most `kMaxMerged` = 4 (newest
  of them), locked.
  - Older ready frames beyond those are skipped as before; older frames still filling are dropped as incomplete.
  - The frame store's ready identity gains `merged` (`cc/frame_store.md`).
- **Conditioning.** conditionInputs conditions each merged frame into the planner's histories (`condition(frame, ...)`: camera tiles, pose, ego-motion rows), oldest first, and releases its slot at once.
  - A merged frame gets no plan, no C2 step record, no `ego_motion_sample` and no rasters. The newest frame is conditioned and planned as before.
  - A merged frame with a camera that is not valid is left out, and the histories re-prime as after a skipped frame.
- **Why 4.** While driving, a gap of three frames already latches `kPlanStale`. Four covers every gap the vehicle can drive through, and bounds the extra conditioning to four calls (2.6 ms each, the G4 median). More matters only while priming, when no plan is due.
- **The camera cache.** A merged frame is not planned, so its phase stream misses one commit, and the plan five frames later on that stream is cold. The warm-up does not cover it, because it runs only while priming. Whether the lag this leaves stays below a frame is for the G4 run to show.
- **The warm-up scheduler.** Each conditioned frame reports its chain start. Merged frames conditioned one by one, oldest first, leave the same lag as one observation of the newest frame (tested).
- **Records (ICD A23).**
  - The newest frame's C2 record gains `mergedFrames` [{frame, conditioned, why, condition_ms, readyByDeadline}], empty when nothing was merged.
  - `stop` gains `mergedConditioned`, `mergedNotConditioned` and `frameStore.merged`.
- **Stub stall (integration runs only).** With `stub_stall_ms` and
  `stub_stall_every` configured, the stub engine delays plans on multiples of
  `stub_stall_every`. That forces FEO to merge arriving frames. The engine
  record and each stalled plan's record carry the stall.
- **Tests.**
  - `cc/tests/frame_store_test.cpp`: three tests of the take. The stress test's consumer takes both ways; merged frames join its ordering and checksum checks. Nine mutations of the take fail the tests.
  - `python/tests/test_merged_frames.py`: tests skipped frames un-priming 66
    frames, conditioned merged frames keeping histories (stub engine), scheduler
    equivalence, and stub stall.
- **On P1 (2026-11-09).** Fake world along the bench route, stub engine. The plan of every 40th frame was stalled by 250 ms (M1) or 350 ms (M2), so FEO merged one or two frames per stall. The same scenario ran before and after the change:
  - Before: every merge skipped its frames (4 and 8 skipped). The agent primed again and stopped on `kPlanStale` 0.4 s after the first stall: 55 and 51 plans in 325 and 321 steps.
  - After: 7 and 14 frames merged, all conditioned, none skipped. No step was un-primed after the first plan, and the agent stayed `kDriving` to the end: 253 and 246 plans in 322 and 315 steps.
  - In M2, the plan after a stall was exactly 300 ms newer than the last one, the `kPlanStale` limit (not exceeded).

## Late camera image (2026-11-09, ICD A28)

- **Why.** Owner decision of 2026-11-09: REQ-DRIVING-023 is followed as written.
  Previously, one image missing the 95 ms deadline set `kCameraMissing` and
  stopped the vehicle. On the simulator host, a run stopped that way after a
  single late image.
- **The rule.** `CameraHistory` (`cc/agent_logic`) keeps each camera's newest valid image to date. conditionInputs hands it the step's images; a camera without one is observed through its newest valid image (present, at that image's frame). `JudgeConditions` is unchanged:
  - only an image *more than* 200 ms older than the step is a condition
    (`kCameraStale`). With images withheld from step k, the stop begins at
    step k+2, matching the adapter's limit reading (ICD A24);
  - `kCameraMissing` now means no valid image of that camera to date;
  - an invalid step image is `kCameraInvalid` immediately and never becomes
    newest. An image marked invalid by the frame store (missing data, or bad
    byte count, width, or height) counts as invalid per C2. Before, only width
    and height were judged.
- **What follows with the checkpoint engine.** The step has no condition, so it
  is conditioned: its pose enters the 66-pose window. The checkpoint gets `None`
  for the late camera, so the frame gets no camera tiles. The step is not
  primed and has no plan.
  - The steps that take that frame as a camera-history frame (5, 10, ... 35 frames later) have no plan either, and the first plan after them on that phase stream is cold.
  - The supervision keeps the newest valid plan in force meanwhile; each of these is a single step without its own plan. The stand-in engine plans as usual.
- **Merged frames.** A merged frame's images count as received when the frame was conditioned (all six valid), as the case evaluators count them. A merged frame with a late camera is still left out of the histories (unchanged), so the histories re-prime after it.
- **Not done.** Conditioning the late image when it arrives, so that its frame keeps its camera tiles and the seven later steps keep their plans. That needs the frame store to hand over an image after its frame's deadline.
- **Tests (`cc/tests/agent_logic_test.cpp`).**
  - `TestCameraHistoryLateImage`: checks 1–2 missing steps (no condition), 3rd
    step (`kCameraStale`), observation frame/size, no image to date
    (`kCameraMissing`), invalid image exclusion, and merged frames. While
    driving, a single late image causes no stop, and stopping starts at the
    third missing step.
  - The scripted scenario (`RunScenario`) passes its cameras through
    `CameraHistory` as well. Front images withheld from step 60 start the stop
    at step 62 with `kCameraStale`.
  - Five hand-tested mutations failed these tests: late camera judged missing,
    invalid image taken as newest, merged frames uncounted, or newest image two
    frames younger. The fifth was an inclusive 200 ms limit.
    `agent_logic_mutations.py` keeps only that last check (`camera stale comparison > becomes >=`).

## Nav prefetch (2026-11-10, ICD A31)

- **Why.** REQ-DRIVING-013 measures each plan from the newest image of its step. FEO starts a chain only when the step is complete, and the next step's images arrive 100 ms after this step's. On the simulator host a step's newest image to its plan took a median of 96 ms in three straight-route runs of 2026-11-10:
  - waiting for the chain 1.3 ms, rendering the rasters 2.4 ms, conditioning 2.5 ms, the engine call 89.7 ms;
  - every plan later than 100 ms had waited 4.5 to 12.5 ms for its chain: its images were complete while the previous chain still ran;
  - the three runs were 97.5 %, 98.0 % and 99.2 % in time, each with two consecutive misses, so REQ-DRIVING-013 was not met.
- **What a replay shows.** Replaying the three runs' image arrival times through a serial chain with each step's measured costs reproduces each run's misses to within one. With the 2.4 ms render off the chain, two runs have no miss and one has a single miss. This is a replay, not a run: the G4 run decides.
- **The prefetch (`cc/nav_prefetch.h`).** The pose arrives with the world tick, about 40 ms before the last of the six images. The frame store's snapshot sink (`FrameStoreConfig::snapshotSink`) hands each accepted snapshot to the prefetch thread before the ready sink announces a step that snapshot completes. The thread renders the step's rasters at the step's REF pose into buffers of its own (`NavigationInput::RenderInto`).
- **The take.** The step takes its frame's result and uses it only if it is
  what a render on the chain would draw. That requires the same frame, exact
  pose match, and matching newest route announcement identity (none, withdrawn,
  or file and SHA-256). The route observation's announcement, corridor count and issue time are read at the take, as a render there reads them.
  - A render still running is waited for, at most `nav_prefetch_wait_ms` (5 ms).
  - In every other case the step renders on the chain as before. Those cases
    are `not_submitted` (unarmed or full queue), `timed_out`, `route_changed`,
    `pose_changed`, and `render_failed`.
  - Results of older frames are dropped at the take. If an unused or dropped
    render raised a route change, the next take logs it as a `route` record
    with the drawn frame.
- **Exact by construction.** The same renderer draws at the same pose with the same route, so the rasters are byte-identical (tested). The prefetch changes when the rasters are drawn, not what they hold; REQ-DRIVING-006 and -007 read the same records.
- **Lifetimes and threads.** `NavigationInput` renders one at a time via a mutex
  over route state, rasterizer, and working buffer. Thus a fallback chain render
  and the prefetch thread never overlap. A hit's buffers stay in the agent until the next step's, as the member buffers did; the planner copies both rasters in `condition`. The prefetch is created before the frame store, armed after `set_rig` and the navigation input, and stopped after the sources in `de4sdv_agent_fini`.
- **Configuration.** `nav_prefetch` (default `true`) and `nav_prefetch_wait_ms` (default 5). With `nav_prefetch` false, or without `nav_map`, the steps render on the chain as before A31.
- **Records (ICD A31).**
  - C2 gains `navPrefetch`: `{outcome, take_ms}`, or null without the prefetch. `render_ms` stays the render's own time, on whichever thread it ran.
  - `ready.navigation` gains `prefetch` (`{waitMs}` or null).
  - `stop` gains `navPrefetch` with the prefetch's counters and the takes' outcomes.
- **Tests.**
  - `cc/tests/nav_prefetch_test.cpp` (plain, ThreadSanitizer, AddressSanitizer with UndefinedBehaviorSanitizer), with a fake renderer:
    - an unarmed request is refused;
    - a hit holds what was drawn for its own frame and pose;
    - a take waits for a render in flight;
    - a timeout leaves the late result dropped, with its route event carried;
    - older results are dropped, with their events carried oldest first;
    - a full queue drops its oldest request;
    - `Stop` joins the thread;
    - a concurrent producer and consumer over 400 frames.
  - `cc/tests/frame_store_test.cpp`:
    - the snapshot sink runs once per accepted snapshot (not for a duplicate, a late or an overflowing one), outside the store's lock;
    - it runs before the ready sink.
  - `cc/tests/navigation_input_test.cpp`:
    - the route identity through load, re-announcement, SHA-256 mismatch, withdrawal and a missing file;
    - byte-identical rasters at the same pose and route;
    - `RenderInto` equal to `Render`;
    - `Render` and `RenderInto` from two threads (ThreadSanitizer build).
  - Two hand-tested mutations are not in a probe script: removing the render
    lock (ThreadSanitizer reports) and omitting SHA-256 from identity (two
    checks fail).
  - With GCC 11, ThreadSanitizer does not intercept `pthread_cond_clockwait`, which `wait_for` uses, and reports every timed wait as a double lock (a three-line control shows it). The sanitizer build of `Take` therefore waits on a `system_clock` deadline; the shipped build waits on the monotonic clock.
- **Not done.** Two engine changes stay with their own decisions: CUDA graph
  capture (~5.6 ms in an earlier probe) and overlapping conditioning with the
  previous chain.

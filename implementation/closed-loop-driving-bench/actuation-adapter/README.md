# Actuation adapter (S2) — INC-DRIVING-001, slice 10b

The adapter is the only element that touches the simulated vehicle control. It
subscribes to the `de4sdv/driving/command` mw::com event (ICD v2 §2, service id
7404) and converts commanded acceleration and front-wheel angle into CARLA
`VehicleControl` (`throttle`, `brake`, `steer`). It applies that control to the
`hero` vehicle and publishes actuation state on `de4sdv/driving/actuation_state`
(service id 7405). When no valid command reaches actuation for 200 ms of
simulation time, the adapter applies its stop response (REQ-DRIVING-028). That
stop latches for the run.

| File | What |
|---|---|
| `adapter_core.{h,cpp}` | decision logic, pure C++17, no simulator or middleware; thread-safe |
| `adapter_config.{h,cpp}` | ICD v2 §5 vehicle configuration + calibration table |
| `log_records.h` | the §6 JSONL record builders (header-only, unit tested) |
| `json_lite.{h,cpp}` | minimal JSON parser for the one configuration document |
| `tests/adapter_core_test.cpp` | simulation-based unit tests (plain g++) |
| `tests/simulated_vehicle.h` | longitudinal point mass + lag + kinematic bicycle, steering with its own maximum (70°, CARLA's mkz_2020) |
| `tests/fit_calibration_test.py` | tests the calibration fitter on synthetic step responses, and its refusals of a side a log cannot support |
| `tests/test_libcarla_shell.py`, `tests/test_shell_vehicle_steering.py` | static checks of the LibCarla shell: list lifetime; the steer's full scale from the vehicle |
| `scripts/fit_calibration.py` | fits the acceleration→pedal table from `world.jsonl`; refuses a side with too few samples or a non-monotonic pedal |
| `actuation_adapter_main.cpp` | S-CORE mw::com + LibCarla shell |
| `BUILD.bazel` | Bazel targets (S-CORE toolchain, LibCarla 0.9.16) |
| `mw_com_config_actuation_adapter.json` | mw::com service types/instances (7404, 7405) |
| `config/vehicle_limits.json` | placeholder run configuration, ICD v2 §5 shape |

## Build and test (this machine)

```sh
cd implementation/closed-loop-driving-bench/actuation-adapter
mkdir -p .build
g++ -std=c++17 -Wall -Wextra -Werror -I. -I../interfaces/include -Itests \
    tests/adapter_core_test.cpp adapter_core.cpp adapter_config.cpp json_lite.cpp \
    -o .build/adapter_core_test
.build/adapter_core_test config/vehicle_limits.json
python3 tests/fit_calibration_test.py
python3 -m pytest -q tests/test_libcarla_shell.py tests/test_shell_vehicle_steering.py
```

Both exit 0 on this machine (aarch64, g++ 11.4). The numbers are in
[Verification](#verification).

## Decision logic

State holds the newest valid command and the simulation time of its actuation
(`CaptureTimeMicros(frame)`). It also holds the reference speed, the PI
integral, the stop latch, and the stop's monotonic stamp.

**Command validity** (ICD v2 §4), checked at arrival on the mw::com thread:

1. `acceleration`, `steeringAngle`, `productionTime` finite;
2. `acceleration ∈ [-max_deceleration, +max_acceleration]`,
   `|steeringAngle| <= max_road_wheel_angle`;
3. `planReference` has at least one non-NUL character;
4. `-5 ms <= arrival − productionTime <= 300 ms` (monotonic, same host).

The lower bound is the v2 addition: a stamp in the future is not trusted. Any
command produced more than 5 ms after its arrival (clock skew or a replayed
sample) is dropped. An invalid command changes nothing and is counted per
reason; the shell logs it as `in.command` with `valid:false` plus a `drop`
record with the reason. A command that arrives before the first world snapshot
is held and applied at the first tick (its actuation time is that tick). A
command that arrives after the stop is latched is rejected with `stop_latched`.

**Watchdog.** On every world tick, if a command is in force and
`tickMicros − lastActuationMicros > 200000`, the adapter starts its stop. The
comparison uses integer microseconds, so the stop begins at the third tick after
the last actuation (300 ms), not the second (200 ms). With a command every 100 ms,
two missed commands mean the path has stopped (REQ-DRIVING-028). A command
arrives about one period after its frame's tick. Therefore one late command sees
exactly 200 ms at the tick before it, just as one missed command does; neither
starts the stop. On the simulator host, the earlier `>= 200000` stopped the
vehicle about 2 s into a run with no missing commands. In that run, one command
arrived 2 ms after the next tick. The stop then reaches actuation 300 ms of
simulation time after the last applied command, REQ-DRIVING-028's limit. The
stop latches: later commands are rejected, and the latch never clears within
the run.

**The stop.** `acceleration = −min(4, max_deceleration)`: −4 m/s² on the
placeholder vehicle, or −3 m/s² on a vehicle limited to 3 m/s². Thus the stop
never violates REQ-DRIVING-012. Steering is held at the last valid command's
`steeringAngle` (0 if none was ever applied). At standstill (speed < 0.1 km/h,
`standstill_speed_kmh`) the brake is held for the rest of the run. After the
tick that begins it, the stop applies no throttle. A contact can slow the
vehicle faster than the stop's profile, and the speed error would then call for
throttle. When that happens on a tick, the adapter sets the reference speed to
the measured speed and clears the integral's forward part. That tick then brakes
with at least the stop's feedforward. A tick whose error calls for less brake,
but not throttle, stays on speed tracking, so its brake can drop below
feedforward. In the sustained-contact test, 7 of 60 ticks had brake as low as
0.062 against a feedforward of 0.35. While the vehicle follows the profile, the
stop is the same as before.
The tick that begins the stop applies the table's feedforward at the stop's
deceleration, without that guard. That is a brake wherever the table needs a
brake for that deceleration (0.35 at −4 m/s² with the tests' table). It applies
throttle only when coasting already decelerates more than the stop. That occurs
as 0.05 on that one tick for a vehicle limited to 0.25 m/s².
The stop publishes `stopInForce = 1`, `cause = kCommandTimeout`,
`stopSince` (simulation seconds of the stop-begin tick) and `stopSinceMono`
(CLOCK_MONOTONIC seconds of the same tick, ICD v2 §4). The core takes the
monotonic time as an input (`WorldTick::monotonicSeconds`), so both stamps are
testable without a clock.

**Steering.** `steer = clamp(-steeringAngle / vehicle_max_steer_angle_deg, -1, 1)`:
the commanded road-wheel angle over the vehicle's maximum steering angle, as the
model's actuation mapping reads (ICD A30). The shell reads that maximum from
CARLA at start-up, the front wheels' `max_steer_angle` (70° for
`vehicle.lincoln.mkz_2020`); `max_road_wheel_angle_deg` (35°) only bounds a valid
command. The command is positive left, CARLA's `steer` positive right.

**Longitudinal.** A feedforward lookup plus a PI correction on the speed error
against a reference speed integrated from the commanded acceleration:

- `s_ff = throttle_ff(a) − brake_ff(a)`, linear interpolation of the config
  table (clamped at both ends);
- the reference speed anchors to measured speed at the first applied command.
  It re-anchors only if the vehicle diverges more than 5 m/s (for example,
  blocked or teleported); each tick computes `v_ref += a·dt`, clamped at 0;
- `s = s_ff + kp·(v_ref − v) + ki·∫(v_ref − v)dt`, with error clamped to ±5 m/s
  and integral clamped to ±`integrator_limit`. Conditional integration stops
  while effort saturates in the error direction (anti-windup);
- `throttle = max(s, 0)`, `brake = max(−s, 0)`: one pedal, never both;
- `hand_brake` is always false (the model keeps the client's hand brake,
  reverse and gear at their defaults).

**Before the first command** the adapter holds the brake (no latch, no state
event). This is ICD v2 §4's rule: "Before the first valid command, it holds the
brake, without latching a stop."

## Configuration (ICD v2 §5)

One JSON file per run; the commander and the adapter read the same one. The ICD
v2 shape is what `config/vehicle_limits.json` holds:

```json
{"vehicle_blueprint": "vehicle.lincoln.mkz_2020", "wheelbase_m": 2.85,
 "max_acceleration_mps2": 3.0, "max_deceleration_mps2": 8.0,
 "max_road_wheel_angle_deg": 35.0, "max_steering_rate_deg_per_s": 180.0,
 "command_law": "pure_pursuit",
 "longitudinal_controller": {"table": [[-8.0, 0.0, 1.0], [0.0, 0.0, 0.0], [3.0, 0.75, 0.0]],
                             "kp": 0.3, "ki": 0.05, "integrator_limit": 0.3}}
```

The adapter reads:

- the limits and `vehicle_blueprint` (validity, steering clamp, `config` record);
- `command_law`: accepted, logged as `commandLaw`, then **ignored** — the
  commander owns the law, the adapter applies whatever command arrives;
- `longitudinal_controller.table`: rows are `[acceleration_mps2, throttle,
  brake]`; the older object row `{"acceleration_mps2":..,"throttle":..,"brake":..}`
  is still accepted (the calibration fitter used to write it);
- `longitudinal_controller.kp`/`ki` → `speed_kp`/`speed_ki`. The earlier names
  `speed_kp`/`speed_ki` remain valid aliases; `kp`/`ki` win when both are given;
- `longitudinal_controller.integrator_limit`.

Adapter-only extensions, documented here because the ICD does not name them:

| Key | Default | Why |
|---|---|---|
| `longitudinal_controller.standstill_brake` | 1.0 | brake held at standstill |
| `longitudinal_controller.standstill_speed_kmh` | 0.1 | REQ-DRIVING-022 standstill threshold |
| object table rows | — | older calibration files still parse |

Absent `longitudinal_controller`, a built-in demo table is used and the `config`
record says `table_source: "default"`. The numbers in the checked-in file are
placeholders; the run's calibration replaces the table (below).

## Logs (ICD v2 §6)

`<run_dir>/<host-name>/actuationAdapter.jsonl`, one record per line via
`run_log.h`: `t_mono_ns`, `t_real_ns`, `host`, `component`, `event`, `seq`,
`data`. Events: `start`, `config`, `ready`, `in.command`, `drop`,
`out.vehicle_control`, `out.actuation_state`, `stop_response.begin`,
`stop_response.standstill`, `error`, `stop`.

Clock naming follows §6 as follows (`log_records.h` builds and tests these):

- payload fields keep their model names and a sibling `clocks` object names the
  clock of each time field — `out.actuation_state`:
  `"clocks":{"actuationTime":"simulation","stopSince":"simulation","stopSinceMono":"monotonic"}`,
  `in.command`/`drop`: `"clocks":{"productionTime":"monotonic"}`;
- shell-only time fields carry the suffix themselves: `t_sim_ms` (frame × 100,
  exact integer) and `arrival_mono_s`;
- no computed latencies: `in.command` logs `productionTime` and
  `arrival_mono_s`, and the evaluators compute the age;
- `drop` carries the reason, both stamps and `droppedTotal` (the adapter's
  running count of dropped commands, ICD v2 §4 "counted");
- non-finite numbers are JSON `null`.

`out.vehicle_control` carries what was applied:
`{"frame":37,"t_sim_ms":3700,"throttle":..,"brake":..,"steer":..,
"handBrake":false,"trigger":"command|tick|stop|hold",
"controlSource":"actuationAdapter","clocks":{"t_sim_ms":"simulation"}}`.
`stop_response.begin` carries the cause, `actuationTime`, `stopSinceMono` and
the applied acceleration/angle; `stop_response.standstill` carries the cause,
`frame`, `t_sim_ms` and the speed.

## Calibration

The table is the steady-state pedal that holds each acceleration on the pinned
simulator and vehicle. It is speed-independent by design; the PI absorbs the
speed dependence (drag, gear) within its authority.

1. Run a calibration run with **open-loop pedal steps** at several speeds
   (5–25 m/s), with the pacer logging `world.jsonl`. Use constant throttle and
   brake plateaus of 1.5–3 s each over 0.05 pedal steps. Each side needs:
   - **throttle side** (0 to +3 m/s²): use throttle plateaus from light to full
     throttle. Every acceleration from 0 to the vehicle maximum must hold steady
     ticks;
   - **brake side** (−8 to −0.5 m/s²): use brake plateaus from light to full
     brake. Every deceleration down to the vehicle maximum must hold steady
     ticks, including the −4 m/s² stop (REQ-DRIVING-020).

   A normal closed-loop run has few constant-pedal plateaus and is not a
   calibration run. In a recorded 1500-tick straight-route drive, only 9 ticks
   braked above 1 m/s², with changing brake pedals. Only one tick was steady, so
   the fitter refused that run.
2. Fit:

   ```sh
   python3 scripts/fit_calibration.py \
       --world <run_dir>/simulator/world.jsonl \
       --out <run_dir>/calibration_table.json
   ```

   The script computes acceleration as the central difference of speed and
   keeps quasi-steady ticks (constant pedals over neighbouring ticks). For each
   target acceleration, it takes the median pedal within ±0.3 m/s² on that side.
   It prints the residual RMS and writes ICD v2 array rows.

   It refuses a side the log cannot support, exits with status 5 and writes
   no table. A row is *measured* when at least 3 steady ticks lie within
   ±0.3 m/s² of its acceleration (`--min-row-samples`, default 3). A side is
   fitted only when at least 3 rows are measured (`--min-rows`, default 3) and
   measured pedals are monotonic. Monotonic means more deceleration never needs
   less brake, and more acceleration never needs less throttle. The message
   names the side, how many of its rows hold samples and how many, and the
   limits.
   Why these limits: a row's pedal is the median of its ticks. Below three, it
   is one tick or the mean of two, set by a single transient tick. Unsampled
   rows are filled from a wider window or the side's interpolated curve, so a
   side depends on its measured rows. Three measured rows are the fewest whose
   shape the monotonic check can test. Only a row's own ±0.3 m/s² window counts,
   because one tick lies in the windows of up to two neighbouring rows. Both
   limits can be raised, not lowered, and no option writes an unsupported side.

   An unmeasured row gives no shape evidence, so the monotonic check omits it.
   The fitter holds it between surrounding measured rows: a fill below the
   prior row or above the next takes that row's pedal. The written side is
   monotonic, the printed table marks each held row with its fill value, and
   `fit.sides` counts them (`held_rows`). This handles the first row past what
   the run covers. Its wider window reaches further into the covered range than
   beyond it, so its fill can fall below its measured neighbour. For example, on
   the recorded drive above, +3 m/s² filled at 0.5975 under the measured 0.5996
   at +2.5 m/s².

   A single-side run is fitted for that side using `--side brake` (or
   `--side throttle`) with `--other-side-from <config or table JSON>`. The fitter
   copies the other side's rows unchanged, keeping a whole table. The fitted
   side must meet the same limits. `fit.sides` in the output records which
   side was fitted and which was copied from which file; `fit.min_rows` and
   `fit.min_row_samples` record the limits applied.
3. Merge the table into the run's vehicle configuration:

   ```sh
   jq -s '.[0] * {longitudinal_controller:
            (.[0].longitudinal_controller + {table: .[1].longitudinal_controller.table})}' \
       config/vehicle_limits.json <run_dir>/calibration_table.json \
       > <run_dir>/vehicle_limits.json
   ```

4. Check that `fit.residual_rms_mps2` is small (the synthetic test gets 0.027).
   Verify that the row near −4 m/s² has a usable brake value.

`world.jsonl` field names are not fixed by ICD §7 yet. The fitter accepts, at
top level or under `data`, the following fields:
- time: `t_sim`, `sim_time`, `capture_time`, `time`, `t`, `sim_ms` (in ms), or
  `frame`/`frame_index` at 0.1 s;
- speed: `speed_mps`, `speed`, `speed_kmh`, or `velocity` as `[x,y,z]`,
  `{x,y,z}` or `{speed_mps, heading_rad}`;
- the applied control: `control.throttle`/`.brake`, `control_applied.*`, or
  `throttle`/`brake`. It must be the *applied* pedal.

The world side's tick has `data.sim_ms`, `data.velocity.speed_mps` and
`data.control`. Before `velocity.speed_mps` was read, the fitter skipped every
tick of a bench run (the test now holds one real tick). The checked-in table
has therefore never been fitted.

## S-CORE shell

```sh
bazel build --config=x86_64-linux //...:actuation_adapter
MW_COM_CONFIG=$PWD/mw_com_config_actuation_adapter.json \
  ./actuation_adapter --run-dir /runs/r1 --config /runs/r1/vehicle_limits.json \
                      --host-name score --carla-host 192.0.2.10
```

- Service ids in `mw_com_config_actuation_adapter.json`: command 7404,
  actuation state 7405, both `instanceId` 1, event name = last specifier
  segment (ICD v2 §2). A different id in a peer's configuration means the two
  processes do not bind to each other.
- Connects to `--carla-host:2000` and waits up to 20 s for a vehicle with
  `role_name` `hero`. It reads the hero's physics control (wheel positions for
  wheelbase and front wheels' `max_steer_angle`). It logs a `config` record with
  CARLA values, configured values, their deltas, `command_law`, and the table
  source. The front wheels' `max_steer_angle` becomes the steer's full scale
  (`steer_full_scale_deg` in that record). Without one, or with one below
  `max_road_wheel_angle_deg`, the adapter logs an `error` record and exits with
  status 14 before it applies any control.
- Registers `World::OnTick`; the mw::com receive loop runs on its own thread.
  One mutex serialises the core call, `ApplyControl`, the skeleton send and the
  log write in both paths. Each tick passes `MonotonicSeconds()` as
  `WorldTick::monotonicSeconds` — that value becomes `stopSinceMono` when the
  watchdog stop begins.

## Verification

```
$ .build/adapter_core_test config/vehicle_limits.json
TRACKING target=+1.50 m/s^2 mean_accel=+1.5222 error=+0.0222 m/s^2 ...
TRACKING target=+0.00 m/s^2 mean_accel=-0.0010 error=-0.0010 m/s^2 ...
TRACKING target=-2.00 m/s^2 mean_accel=-1.9882 error=+0.0118 m/s^2 ...
STOP mean_decel=-3.9609 m/s^2 duration=5.10 s states=1
STOP_CONTACT ticks=60 throttle_ticks=0 max_throttle=0.000 brake_ticks=60 below_feedforward=7 min_brake=0.0622
STOP_CONTACT_WOUND integral_before=+0.1615 speed_at_contact=16.02 ticks=14 throttle_ticks=0 below_feedforward=0 min_brake=0.3500 feedforward=0.3500
STOP_THROTTLE_FEEDFORWARD begin_throttle=0.0500 ticks=30 throttle_ticks=0 max_throttle=0.0000
STOP_CLAMPED mean_decel=-2.9656 m/s^2 duration=6.80 s min=-3.5384
ADAPTER_CORE_TESTS PASS: 668 checks, 0 failures

$ python3 tests/fit_calibration_test.py
FIT_TABLE rows=23 mean_abs_reproduction_error=0.120 m/s^2 max=0.500 m/s^2
FIT_REFUSED_FEW_SAMPLES rc=5 fit_calibration: brake side not fitted: 0 of its 16 rows hold at least 3 samples ...
FIT_REFUSED_NON_MONOTONIC rc=5 fit_calibration: throttle side not fitted: the pedal of its measured rows is not monotonic ...
FIT_ONE_SIDE brake rc=0
FIT_HELD_PAST_THE_MEASURED_ROWS rc=0
FIT_CALIBRATION_TESTS PASS: 141 checks, 0 failures
```

The same test binary built with `-fsanitize=address,undefined` passes 668/668
with no sanitizer report.

Covered behaviors:
- constant-acceleration tracking (above) and invalid commands changing nothing
  (NaN, out of limits, empty reference, stale, future, non-finite production
  time);
- the watchdog at 300 ms and not at 100 or 200 ms, and one late or missed
  command not stopping the vehicle (the simulator-host case);
- a boundary command preventing the stop, an invalid command not refreshing the
  watchdog, and the 3 s startup hold without latch;
- stop to standstill at ≈4 m/s² with held steering, standstill hold to the end,
  and latching with rejection afterwards;
- stop clamped to a 3 m/s² vehicle (state, control, mean deceleration) and agent
  stop as an ordinary command;
- stop under contact (`STOP_CONTACT`): no throttle while a contact holds the
  vehicle below profile;
- wound-integral contact (`STOP_CONTACT_WOUND`): a stop from 25 m/s winds the
  integral forward. After that, every tick from a one-tick contact brakes at
  least feedforward (0.35 at −4 m/s²);
- throttle feedforward stop (`STOP_THROTTLE_FEEDFORWARD`): no throttle after
  the first stop tick when table feedforward at stop deceleration is throttle
  (0.25 m/s² stop);
- validity window at both edges (−5 ms and 300 ms; `future_production_time`
  below it) and `stopSinceMono` matching the tick input (zero on applied
  commands);
- steering signs, clipping, and full-scale scaling (70° at steer ±1 against 35°
  limit), refusing non-finite, non-positive, or below-limit maxima, plus
  straight steer without it;
- actuation-state bookkeeping, ICD v2 §5 config parsing (array rows,
  `kp`/`ki`/`integrator_limit`, `command_law`) with error cases, and log records
  (field names, `clocks`, `t_sim_ms`, `controlSource`, JSON `null`).

## What is untested

- **The shell is not compiled here.** There is no S-CORE, LibCarla or CARLA on
  this machine. It is syntax-checked (`-fsyntax-only`, `-Wall -Wextra -Werror`)
  against hand-written minimal stubs of its API surface. That catches C++
  mistakes, not API mismatches with Communication v0.6.0 or LibCarla 0.9.16.
- `Event<struct>` with the payload structs: assumed supported because they are
  standard-layout and trivially copyable (the reason `payloads.h` locks that in).
  Not verified on the S-CORE toolchain.
- The CARLA vehicle response: the table in `config/vehicle_limits.json` is a
  placeholder (ICD §5 says so); no CARLA run was made. The wheelbase and max
  steer angle reported by the Lincoln are unknown until the first run's
  `config` record.
- Real latency, drops under load, and mw::com reconnection after the agent
  restarts. The shell counts drops only through the core's reject counts and
  skeleton allocate failures.
- Concurrent-stress of the two threads beyond correctness of the locking design.

## ICD v2 issues (reported, not patched here)

1. **§6 says two different things about time fields.** Payload fields use fixed
   model names (`productionTime`, `actuationTime`, `stopSince`), so they cannot
   add clock suffixes. Implemented as: payload fields keep model names with
   sibling `clocks`; shell-only fields add suffixes. Proposed: state that rule
   in §6, and fix `clocks` values as `simulation`, `monotonic`, and `real`.
2. **§2 service id alignment (resolved on `origin/main`).**
   `state-publisher/mw_com_config_state_publisher.json` now uses `7401`–`7406`
   matching §2 (updated from earlier `21001`–`21005` placeholders).
3. **`stop_response.standstill` "with the cause"** — ambiguous whether the
   standstill record also carries the cause. Implemented with it.
4. **§7 `world.jsonl` field names** are still unfixed. The calibration extractor
   reads the world side's tick (`data.sim_ms`, `data.velocity.speed_mps`,
   `data.control.{throttle,brake}`). It also reads the earlier names (`t_sim`,
   `speed_mps`, `control.{throttle,brake}`).
5. **`ActuationStatePayload` has no actuation-issue time.** Thus an evaluator
   cannot compute issue-to-actuation latency from the payload alone. The log
   records carry both stamps.

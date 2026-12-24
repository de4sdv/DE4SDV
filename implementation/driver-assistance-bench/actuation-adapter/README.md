# Actuation adapter (INC-DRIVING-002)

Status: draft, not yet validated. The host's unit tests pass. On the S-CORE host against CARLA 1.0, p10-1 try 4 (SID 20261119T160111Z, 2026-11-19, `eae0a6ef`) accepted 108 of 109 commands (C4). The Launch Manager then ended it with the stalled candidate (C3). In p10-2 attempt 3 (SID 20261120T092051Z, 2026-11-20, `39a964a2`) and S1 (SID 20261121T014447Z, 2026-11-21, `508649ba`), the adapter applied candidate commands in every run.

## The problem

The bench judges VisionPilot's driving command on the Eclipse S-CORE path. The command must reach the simulated vehicle over that path and nowhere else (REQ-DRIVING-038). The actuation must also detect lost, delayed, repeated, or corrupted commands (REQ-DRIVING-039) and must not apply them (REQ-MW-006).
The adapter is the actuation end of that path. See `part def DrivingCommandActuationAdapter` in the Phase 8 realization
(`textual-notation-of-model/packages/shared-assets/adas-ad/driver_assistance_physical_software_realization.sysml`, cited below as PSR).

## What it does and does not do

It does:

- subscribe to the `driving_command` event (ICD.md: service 7411, `DrivingCommandEventPayload`);
- take the simulation time and the ego vehicle's speed from each world snapshot of its simulator client;
- reject a command it detects as lost, repeated, corrupted or delayed, and apply nothing in its place;
- apply an accepted command once, at its arrival, as CARLA's Ackermann control;
- log every input and output.

It does not:

- run a PI loop or any other controller;
- run a watchdog, stop the vehicle or apply a neutral control. The model gives it no stop response
  (the part def: "It has no stop response of its own"). After a rejection, the simulator keeps the last valid
  control;
- set the autopilot or apply any other control (the part def: "The autopilot of the ego vehicle stays off");
- tick the world, or publish anything on S-CORE communication.

## Rules and their source

All come from the `transformationRule` of signal mapping `MAP-DRIVING-DA-COMMAND` ("rule" below) and
`DrivingCommandActuationAdapter` ("part def"). The adapter counting decision of 2026-11-18 amended them.
`tests/test_actuation_adapter_model_rules.py` reads the rule and numbers from the model file at test
time and compares them with `actuation_core.h`.

| Rule | Implemented as | PSR element |
|---|---|---|
| Reference count | the highest `sequenceCount` among the commands received earlier in the run whose check value holds; 0 before the first | rule, part def |
| Corruption | `DrivingCommandCheckValue(command) != checkValue` (ICD.md's CRC32), checked first; the reference stays | rule, part def |
| Repetition | `sequenceCount <= reference`, also an older count; the reference stays | rule, part def |
| Loss | `sequenceCount > reference + 1`: the command that reveals the gap is rejected and its count becomes the reference | rule, part def |
| First command | the reference starts at 0, so the first command must carry 1 ("from 1 in each run") | `dataTypeAndUnit`, part def |
| Delay | for `sequenceCount == reference + 1`: `round(newest * 1000) - round(issue * 1000) > 100` in whole ms. Accepted or not, the count becomes the reference. A missing snapshot or non-finite time is a delay | rule, part def |
| Nothing in its place | a rejected command is logged and dropped | rule, part def |
| Steer | `-steeringAngle * pi / 180` rad, positive to the right | rule |
| Speed | `max(0, v + 2 * acceleration)`, v from the newest snapshot | rule, part def |
| Acceleration, jerk, steer speed | unchanged; `10.0`; `0.0` | rule |

The constants match upstream's own simulator path at `014e0e7a`
(`Simulation/CARLA/ROS2/src/carla_control_publisher/carla_control_publisher/carla_control_publisher_node.py:44-53`).

What the reference count costs: a late command or repetition costs that one command. A loss or corruption
costs the lost or corrupted command and the next one, which reveals the gap. None of them makes later
valid commands fail. However, a corruption that the check value misses is not one of them. With a higher count
it would become the reference count, and later valid commands would be rejected as repetitions. A gap of k
lost commands in a row costs k + 1 commands: the k lost ones and the one that reveals the gap. A lost count
that arrives late is a repetition.

Readings the model leaves open:

- **Delay boundary.** The 0.05 s step makes every simulation time a whole number of milliseconds (ICD.md).
  Thus, two steps are not a delay, although `12.55 - 12.45` is `0.10000000000000142` as doubles.
- **An issue time newer than the newest world time** is accepted; the model rejects only an older one.
- **A non-finite control**: the core accepts the command (its count becomes the reference); the shell does
  not send the control and logs an `error`.

## Records

`<run_dir>/<host>/actuationAdapter.jsonl`, in the record format of the closed-loop bench. The field names are
this component's proposal.

| Event | Data |
|---|---|
| `in.world_snapshot` | `frame`, `t_sim_s`, `egoPresent`, `speed_mps`, `kept` |
| `in.driving_command` | `seq`, `crc_ok`, `issueTime_sim_s`, `newestWorldTime_sim_s`, `verdict`, `referenceSeq` and the command's fields |
| `drop` | `reason` (`loss`, `repetition`, `corruption`, `delay`), `seq`, `referenceSeq` and both times |
| `out.ackermann_control` | `frame`, `t_sim_s` (of the newest snapshot), `seq` and the five floats given to the client |
| lifecycle | `start`, `config`, `ready`, `error`, `stop` |
| `supervision` | `state` `start` (`period_s`, `running_reported`), `stop` (`alive_reported`), `off` or `error` (`reason`), and `t_mono_s` |

`referenceSeq` is the reference count the decision was made against, before the command.

## Supervision by the Launch Manager

The supervision decision of 2026-11-18 has the Launch Manager supervise the adapter by its alive notifications
(`alive_ticker.h`). Once subscribed to the command event after the `ready` record, the adapter reports running.
From then on, its receive loop gives one alive notification per 0.1 s, even with no command, and none after stop.
After a stall of the loop it gives one notification and then the period again, never a burst.
`lifecycle_client_score.cpp` is the client on Lifecycle v0.10.0 (`alive_cc`, `lifecycle_cc`). Without
`LCM_ALIVE_INTERFACE_PATH`, that is, not started by the Launch Manager as a supervised component, the adapter runs
unsupervised and records `supervision` with `state` `off`. The values, the run targets and the reaction are in
[`../launch-manager/README.md`](../launch-manager/README.md).

## The wait for the ego vehicle

`config/adapter.json` sets `hero_wait_s` to 400 s. The adapter connects, then checks for the vehicle with role
name `hero` every 200 ms until that time passes (`simulator_client_carla.cpp`, `Connect`). It reports running
only after finding it. The world side holds its first tick until the session's go file. A client connecting before
then sees no actor until the next tick, so the adapter cannot find the vehicle before the go.

- The session's go comes at most 380 s (`GO_LIMIT_S` of `session/da_session.sh`) after the S-CORE start step
  began, its SSH call at most 35 s later. The adapter starts inside that step, after the staging and the identity
  record (66 s after the step began in the first recorded p10-2, 20261119T174606Z).
- The Launch Manager gives the adapter 420 s to report running (`ready_timeout_ms` 420000 in
  `../launch-manager/config/launch_manager_config.json`).
- 400 s is the go limit plus 20 s, leaving 20 s to connect and report before the ready time-out. The go file
  can arrive up to 415 s after the start step began (go limit plus SSH call). Thus, the wait covers that worst
  case only while the adapter starts at least 16 s into the step. Measured: 66 s (calib_steer) and 59 s (run 1) in
  20261119T174606Z.

Why: in run 1 of that session the go came 81 s after the adapter's start. The old 20 s wait gave up
(`simulator client: no vehicle with role_name hero`). The Launch Manager then switched to its fallback run target.
The built-in default of `adapter_config.h` stays 20 s. The S-CORE host takes `adapter.json` from the session's kit
(`../score-path/scripts/stage_score_side.py`), never from the bundle, so the value needs no rebuild.
`../score-path/tests/test_score_side_scripts.py` pins it against the go limit and the ready time-out.

## mw::com values (B6 manifests)

ICD.md fixes service id 7411, specifier `de4sdv/driver_assistance/driving_command`, and the event name. The rest
of `mw_com_config_actuation_adapter.json` follows the lead's choice and the warning request's pattern. The
candidate's configuration (`../score-path/config/mw_com_config_vision_pilot.json`) now carries the matching B6
manifest values:

| Value | Choice |
|---|---|
| Service type name | `/de4sdv/driver_assistance/DrivingCommand` |
| Event id, instance id, binding | 1, 1, SHM |
| Subscribers | 1, the adapter |
| Sample slots | 25, as INC-DRIVING-001's driving command event (7404), the same kind of event: one command per plan, from the planner's process to the actuation adapter |
| ASIL level | `B` on the instance and `global.asil-level` `B`, by the supervision decision of 2026-11-18; Communication v0.6.0 requires the global level with it. No ASIL claim |
| Application id | 3413, distinct from the host's other processes, which share one uid |

The candidate's side is `../score-path/config/mw_com_config_vision_pilot.json`.

## Files and tests

`actuation_core` holds the rules (C++17), and `adapter_shell` applies and logs. `simulator_client.h` is the
simulator client as a plain function interface, `simulator_client_carla.cpp` is its CARLA 1.0 unit (C++20), and
`actuation_adapter_main.cpp` is the S-CORE application.

```sh
python -m pytest -q implementation/driver-assistance-bench/actuation-adapter/tests
```

The suite is registered in `SUITES` of `tools/run_bench_unit_tests.py`. It builds the core and shell tests with
g++ as C++17 and C++20 and drives the shell against a fake client. It also checks the CARLA unit and the main by
their text. The main is compiled for syntax against the closed-loop bench's mw::com mock, which is not S-CORE.

## What B2 and the phase 10 probes showed (and local unit-test limits)

On the S-CORE host, the B2 workspace built and linked against CARLA 1.0 (`@libcarla//:client`), `mw::com`
(`@score_communication//score/mw/com`), `//de4sdv_da_bench/interfaces:driver_assistance`, and Lifecycle
(`@score_lifecycle//score/launch_manager:alive_cc`, `:lifecycle_cc`).

- **p10-1 try 4:** ran the S-CORE build check and clip replay (`ENTRY_SCORE_P10_1`) against CARLA 1.0 with the real
  `mw::com` proxy. It did not run `ASM-DRIVING-005` or `ASM-DRIVING-006`.
- **ASM-DRIVING-005 (`calib-decel`):** ran on the simulator host alone before S-CORE start, without a candidate or
  adapter (`../world-side/README.md`). It tested commanded against achieved deceleration up to 5.0 m/s², with a jerk of
  10.0, on the scenario's vehicle and road.
- **ASM-DRIVING-006 (`calib-steer`) and `SC-DRIVING-*`:** `p10-2 attempt 3` and `S1` ran these across the simulator host
  and S-CORE host together via the adapter. With the ego vehicle placed right of its lane centre, candidate commands
  turn it left by yaw-rate sign.

- **Local unit-test limit:** no LibCarla is on the local dev host, so local unit tests do not compile
  `simulator_client_carla.cpp`. At stop, a snapshot callback already running when `RemoveOnTick` returns is not
  waited for.
- **Drops and S1 status:** candidate issue times must stay within 0.1 s of simulation time of the newest snapshot.
  A single drop costs at most two commands, and a gap of k lost commands costs k + 1. During that gap, the
  simulator keeps the last valid control. In `S1`, camera image drops left verification cases inconclusive, and
  target-runtime verification remains open (`GAP-DRIVING-014`).

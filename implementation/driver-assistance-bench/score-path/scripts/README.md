# The S-CORE host's session entries

Status: draft, not yet validated. Beyond the dry runs in `../tests/` (a fake Launch Manager and stub components), the
entries have run on the S-CORE host. They ran in p10-3 run 2, p10-1 try 4, p10-2 attempt 3, and S1. In S1 (SID
20261121T014447Z, 2026-11-21, `508649ba`), each of the 16 runs had a start and a stop. The stop run also ran
`path_stop.sh`, and every step ended with 0.

## The problem

The session (`../../session/da_session.sh`) drives the S-CORE host through four entries of
`../../session/entrypoints.env`. Their contracts are in the session README, "Entry-point contracts". The Launch
Manager lane (`../../launch-manager/`) fixes the paths, the start order and the stop. These scripts fill those
entries. They stage what the configuration names under `/tmp/de4sdv-da-bench`, run the Launch Manager as root, and
collect what it leaves behind.

## The scripts

| Script | Entry | What it does |
|---|---|---|
| `start_score_side.sh <out> <carla_host or none>` | `ENTRY_SCORE_START` | stages (mode full with a CARLA host, mode path with none) and starts the Launch Manager as root and detached. It waits until the identity recorder reports running and the processes of the mode exist. It then writes `$DA_STAGE/state/score_side.env`. It does not wait for the candidate's own report, because that report needs the world's images. So the session starts the world pacer next, within the 420 s ready timeout |
| `stop_score_side.sh <out>` | `ENTRY_SCORE_STOP` | sends SIGTERM to the Launch Manager, then waits `DA_STOP_TIMEOUT_S` (45 s). After that timeout, it sends SIGKILL and exits 7. It collects the Launch Manager's log, the run directory, and the candidate's working-directory output (`.rrd`, visualization, and `frames.csv`) into `<out>/score_side/`. It also collects the staged configuration, the clocks, and `SHA256SUMS` into `<out>/score_side/`. The Launch Manager's lines on the supervision (the expiry and the run-target switch) go to `supervision_events.txt`. Where the stage and `<out>` share a filesystem, the script collects the candidate's Rerun record (`.rrd`) as a hard link. Otherwise, it collects that record as a copy. Its path, size, and sha256 go to `<out>/candidate_rrd.json` and one `CANDIDATE_RRD` line. The record stays on the host: the session's pack leaves every `.rrd` out |
| `path_stop.sh <out>` | the stop run's step `path_stop_<run>` (go + 12 s) | refuses (rc 10) unless a Launch Manager of mode full runs. It runs the staged bundle's `bin/lm_control_client` as root, switching the Launch Manager to `path_stopped` (`../../launch-manager/README.md`). Within `DA_PATH_STOP_EFFECT_S` (5 s), it checks that the adapter, gatewayd, and someipd ended while the candidate and recorder run. It prints `{"runTarget":"path_stopped","stopInstantRealNs":<int>,"stopInstantMonoNs":<int>,"rc":<int>}` and exits with its rc. The stop instant is the client's (when `path_stopped` became active, on real and monotonic clocks). Without a settlement, it is the request's. rc 0 stopped; 3-6 client's; 11 no client in bundle; 12 no record; 13 no effect. `<out>/path_stop.json` holds the client's record and the processes before and after |
| `disk_check.sh <out> <need_bytes> <need_stage_bytes>` | `ENTRY_SCORE_DISK` | before `p10-2`'s first run: checks room for every run's Rerun record. The session's budget is 88 MB per second of planned candidate running, plus 10 % and 5 GB. Exits 9, "DISK SPACE SHORT", when `<out>`'s filesystem (and on another filesystem the stage's) lacks room; writes `<out>/disk_check.json`; deletes nothing |
| `stage_score_side.py` | (helper) | lays out `bin/`, `lib/`, `config/` (with `de4sdv_score_interface.conf` naming the candidate's manifest), and `etc/` (`launch_manager_config.bin` and `mw_com_config.json`). It also lays out `vision_pilot/` (working directory with `config/vision_pilot.conf`, `H.yaml`, `homography_C_matrix.yaml`, and the networks). Finally, it lays out `facts/` (the patch series and upstream revision the identity recorder reads), `run/`, and `state/` |
| `score_config_record.py <stage> <out.json> [<speed_limit>]` | (helper) | after a start is up: reads the staged `vision_pilot.conf` values (`source.mode`, `engine.provider`, `model.precision`, `visualization_on`, `rrd_on`, `speed_limit`). It also reads `hero_wait_s` from `adapter.json`, the conf's sha256, and the identity record's sha256 of that file. It writes those into `<out>/score_config.json` and one `SCORE_CONFIG` line. The start also copies the staged conf to `<out>/vision_pilot.conf`. `DA_SPEED_LIMIT` (the session's value for the setting, 5.833 m/s for `SC-DRIVING-012@20`) is staged as `speed_limit`. Without it, upstream's 33.3 m/s stays, and the record says so |
| `score_platform_record.py <bundle> <out.json>` | (helper) | after `score_config_record.py`: reads the bundle facts (`score_lifecycle@<v>`, `score_communication@<v>` from `facts/score-mod-explain.txt`, and the gateway commit from `facts/sources.txt`). It also reads this host's GPU (`nvidia-smi --query-gpu=name,driver_version --format=csv,noheader`; `DA_NVIDIA_SMI` names another program). It writes both into `<out>/score_platform.json`, one `SCORE_PLATFORM` line, and one `SCORE_GPU` line (a JSON object each). An unreadable value is `{"absent": <reason>}`, never the kit's pins (`score-build/pins.sh`); it never fails the start |
| `derive_path_only_config.py` | (helper) | derives `../config/launch_manager_config_path_only.json` from the Launch Manager lane's file. `supervised_path` loses `vision_pilot` and `actuation_adapter`, and everything else stays. `--check` fails when the committed file is stale |
| `lib_score_side.sh` | (sourced) | the settings (`DA_STAGE`, `DA_B2_BUNDLE`, `DA_SUDO`, `DA_PYTHON`), the process lookup by staged path, the state file and the clock record |

## The camera calibration

The session gives the calibration of the CARLA camera as `DA_CAMERA_CALIBRATION_DIR` (a directory with `H.yaml` and
`homography_C_matrix.yaml`). Every p10-2 run passes it: `env DA_CAMERA_CALIBRATION_DIR=<dir> bash
start_score_side.sh <out> <carla_host>`. The start passes it to the staging helper as `--calibration-dir`. That is
the only name.

- Mode full refuses to start without it (exit 3, before the stage is touched). It never takes the bundle's
  `config/visionpilot/` files, which are upstream's calibration of another camera: a judged run on them would use the
  wrong geometry. A directory that lacks one of the two files is refused in both modes.
- Mode path runs no candidate. There, and only when no directory is given, the bundle's files stand in, because
  the identity recorder hashes the staged files.
- Each start writes `<out>/camera_calibration.json` with the mode, the source (`DA_CAMERA_CALIBRATION_DIR` or the
  mode-path fallback), and the directory. For each file, it writes the source path, source sha256, staged path,
  and staged sha256. The candidate record hashes the staged files, so the record and this file agree.
- p10-1 (`../../score-build/scripts/p10_1_check.sh`) is no judged run. Without the session's directory, it copies
  upstream's files into `<out>/p10_1_calibration/` with a `SOURCE.txt` that names them as a stand-in, and starts with
  that directory.

## Repeated starts and stops

One p10-2 starts and stops the S-CORE side three times (calib_steer, run1, run2), each with its own `<out>`, while the
world keeps ticking.

- The start refuses with exit 4 only while a Launch Manager really runs. A Launch Manager runs when the state's pid
  is alive with command line `LM_BIN`, or when a process runs `$DA_STAGE/bin/launch_manager`. A stale pid that another
  process reused counts as nothing, and the stop never signals such a process either.
- The stop marks the stage `state/collected` only after a complete collection. A start clears the stage only with
  that mark. Without that mark (because a stop never ran or failed), the start first collects the stage into
  `<out>/previous_stage/`. That collection also ends staged processes left without a Launch Manager. If that
  collection fails, the start refuses (exit 3) and leaves the stage as it is.
- The start never waits for a camera image or for the candidate's report. The world holds its first tick until the
  session's go file, which the session writes after the start returns.

## Mode path

The p10-3 test publisher (`../../ivi-warning/injector/`) offers the candidate's warning-request instance, so the
candidate's process must not run then. p10-1's late subscriber also needs the record's only subscriber slot. Mode
path stages the derived configuration: the identity recorder, someipd and gatewayd only. The recorder then hashes
that file verbatim, so the record shows the mode.

## What these scripts assume of the other lanes

- The bundle (`/opt/da-b2/bundle`) is the bundle step of `../../score-build/build_score_bench.sh`. The staging
  reads these paths of it:

  | Bundle path | Produced by | Read by |
  |---|---|---|
  | `bin/vision_pilot`, `bin/actuation_adapter`, `bin/gatewayd`, `bin/someipd` | the S-CORE build | `stage_score_side.py` (required) |
  | `bin/launch_manager` | the S-CORE build (`@score_lifecycle//score/launch_manager:launch_manager`) | `stage_score_side.py`; `start_score_side.sh` refuses without it |
  | `bin/identity_recorder`; `bin/candidate_record_probe`, `bin/warning_injector`, `bin/ort_cuda_check` | the S-CORE build (`//de4sdv_da_bench/identity-recorder:identity_recorder`, `:candidate_record_probe`, `//de4sdv_da_bench/ivi-warning/injector:warning_injector`, `//de4sdv_da_bench/score-build/workspace:ort_cuda_check`) | `stage_score_side.py` (the first required) |
  | `config/launch_manager/launch_manager_config.bin` and `.json` | Lifecycle v0.10.0's `launch_manager_config` rule, `//de4sdv_da_bench/launch-manager:de4sdv_lm_config`; the JSON is the converted file | `stage_score_side.py`, mode full |
  | `config/launch_manager/launch_manager_config_path_only.bin` and `.json` | the same rule, `:de4sdv_lm_config_path_only`, over `../config/launch_manager_config_path_only.json` | `stage_score_side.py`, mode path |
  | `config/launch_manager/mw_com_config_launch_manager.json` | the bundle step, a copy of `../../launch-manager/config/mw_com_config_launch_manager.json` | `stage_score_side.py`, both modes, as `etc/mw_com_config.json` |
  | `config/gateway/someip_gateway_config_warning.bin` | the gateway build | `stage_score_side.py` |
  | `config/visionpilot/vision_pilot.conf`, `H.yaml`, `homography_C_matrix.yaml` | upstream's `config/`; the C matrix by upstream's `scripts/find_homography_C_matrix.py`, as upstream's CMake build makes it | `stage_score_side.py`; the calibration only in mode path and p10-1 |
  | `share/visionpilot/modules/models/weights/*.onnx`, `share/visionpilot/assets/` | the S-CORE build | `stage_score_side.py` |
  | `lib/*`, `facts/*.diff`, `facts/SHA256SUMS` | the S-CORE build; `facts/*.diff` is exactly the patch series that `facts/SHA256SUMS` lists (the build's own diffs are under `facts/build/`) | `stage_score_side.py`; the identity recorder refuses a `.diff` that `SHA256SUMS` does not list |

  `../../score-build/tests/test_score_build.py` (the bundle contract test) reads this script and the build script's
  bundle step and checks that the bundle step produces every path above.

  The staging takes a `.bin` only when the JSON beside it is byte-for-byte the bench's file for that mode. The start
  stages that JSON as `config/launch_manager_config.json`, and the identity recorder hashes it. Otherwise the daemon
  would run a configuration that the record does not name, so the staging refuses (exit 3). The start passes
  `--require-serialized`, so a missing `.bin` or JSON refuses too. The daemon reads
  `etc/launch_manager_config.bin` relative to its working directory, the stage (Lifecycle v0.10.0
  `score/launch_manager/src/daemon/src/run.cpp`).
- The daemon also offers its LmControl service (`LaunchManager/StateManager/Instance`) through mw::com and gives
  mw::com no path, so mw::com reads `./etc/mw_com_config.json` in the stage (communication v0.6.0
  `score/mw/com/runtime_configuration.cpp:31`). Without that file it aborts at once, as in session 4's rehearsal on
  the L4. In both modes, the staging puts the bundle's `config/launch_manager/mw_com_config_launch_manager.json`
  there when it is byte-for-byte the bench's file. Otherwise, the staging refuses (exit 3), and with
  `--require-serialized` it refuses when the file is missing. The staging records that file as
  `launch_manager_mw_com_config` in `state/staging.json`. Its application id is 3417, unique on the host. The reasons,
  with file and line at the pins, are in `../../launch-manager/tests/test_launch_manager_mw_com_config.py`.
  The daemon finds no logging configuration in the stage, so it falls back to console logging at warning level.
  Baselibs v0.2.17 sets that fallback (`score/mw/log/detail/registry_aware_recorder_factory.cpp:129-132`,
  `score/mw/log/configuration/configuration.h:113-116`). Because of that, C3's warning line
  (`Alive Supervision ( vision_pilot ) switched to EXPIRED , ...`) shows, while info and debug lines do not.
  Lifecycle v0.10.0 logs that expiry in `alive_monitor/details/supervision/Alive.cpp:554-573`.
  The switch to `fallback_run_target` after a supervision failure has no line at warning level.
  `handleRecoveryRequest` (`process_group_manager/process_group_manager.cpp:335-370`) logs only at debug.
  The warning `Problem discovered, activating recovery state: fallback_run_target` (`:406`) comes only from a graph in
  an undefined state, not from a supervision failure. p10-1 run 20261119T134840Z showed that: an expiry, the switch's
  stops, and no such warning line. So C3 judges the switch by its effect, and the stage needs no logging
  configuration.
- The bundle holds `bin/identity_recorder` and, for p10-1 and p10-3, `bin/candidate_record_probe` and
  `bin/warning_injector`. The `bazel` stage builds them and the bundle step copies them.
- The Launch Manager logs the expiry of an alive supervision on its standard output. The switch to
  `fallback_run_target` stops each component outside it with SIGTERM. After its `shutdown_timeout_ms`, the switch sends
  SIGKILL with the warning `Process ( <name> ) did not respond to SIGTERM, sending SIGKILL`
  (`process_group_manager/details/process_info_node.cpp:488-509`). `stop_score_side.sh` copies lines matching `expired`,
  `run target`, `fallback`, `supervision`, `SIGKILL`, or `terminat` (any case). The exact wording is upstream's, and
  only p10-1 shows it.

## Tests

```bash
python -m pytest -q implementation/driver-assistance-bench/score-path/tests
```

`fake_launch_manager.py` reads the JSON configuration and aborts like the daemon when `etc/mw_com_config.json` is
missing or lacks the daemon's instance. It starts the components in the configuration's order as stub processes.
It holds the dependents of a Reporting component until the component's run log says it reported running.
On SIGTERM, it stops the components in reverse order. It can ignore SIGTERM, exit early, or play an expiry and the
run-target switch. The fakes show the scripts' logic, not Lifecycle's behavior.
